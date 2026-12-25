import logging
import re
from collections.abc import Mapping
from datetime import date, datetime, time, timedelta

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ParseError
from rest_framework.response import Response
from rest_framework.views import APIView as DRFView

from .domain import RuleError, add_block, available, can_change, effective_schedule, local_dt, phone_number, reserve, save_schedule, save_weekly, set_status
from .models import Block, Booking, LookupGuard, Schedule, Service, Shop, WeeklyHours
from .permissions import IsOwnerToken
from .serializers import BlockSerializer, BookingSerializer, ScheduleSerializer, ServiceSerializer, ShopSerializer, WeeklyHoursSerializer

security_log = logging.getLogger('security')


def _has_nul(value):
    """PostgreSQL text cannot hold NUL; the driver raises instead of storing it."""
    if isinstance(value, str):
        return '\x00' in value
    if isinstance(value, Mapping):
        return any(_has_nul(v) for v in value.values())
    return isinstance(value, list) and any(_has_nul(v) for v in value)


class APIView(DRFView):
    """Base of every endpoint: a body no view could use is a client error (400), not a crash (500)."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permissions first
        if request.method in ('POST', 'PATCH') and (not isinstance(request.data, Mapping) or _has_nul(request.data)):
            raise ParseError({'error': 'البيانات المبعوتة مش مظبوطة.'})


def healthz(request):
    return JsonResponse({'ok': True})


def _error(exc):
    return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)


def _usable_year(d):
    # Far-off years overflow once a timezone or a duration is applied.
    return 2000 <= d.year < 3000


def _parse_day(value):
    try:
        day = date.fromisoformat(value or '')
    except (ValueError, TypeError):
        return None
    return day if _usable_year(day) else None


def _parse_start(value):
    try:
        start = datetime.fromisoformat(value or '')
    except (ValueError, TypeError):
        return None
    if timezone.is_naive(start) or not _usable_year(start):
        return None
    return start


def _parse_time(value):
    """Shop-local wall time. Raises ValueError for anything else, including a time with its own UTC offset."""
    parsed = time.fromisoformat(str(value or ''))
    if parsed.tzinfo:
        raise ValueError('offset not allowed')
    return parsed


def _parse_flag(value):
    return value is True or str(value).lower() in ('true', '1', 'on')


def _text(value):
    return value if isinstance(value, str) else ''


def _active_service(value):
    raw = str(value)
    if raw.isascii() and raw.isdigit() and len(raw) < 15:
        return Service.objects.filter(pk=int(raw), active=True).first()
    return None


def _guest_booking(code, phone):
    """Guest access to one booking requires knowing both its code and phone."""
    code = _text(code).strip().upper()
    try:
        normalized = phone_number(_text(phone))
    except RuleError:
        return None
    if not re.fullmatch('[0-9A-F]{24}', code):  # the shape booking_code() produces
        return None
    return Booking.objects.filter(code=code, phone=normalized).first()


class ServiceList(APIView):
    def get(self, request):
        return Response(ServiceSerializer(Service.objects.filter(active=True), many=True).data)


class ShopDetail(APIView):
    def get(self, request):
        shop, _ = Shop.objects.get_or_create(pk=1)
        return Response(ShopSerializer(shop).data)


class ScheduleList(APIView):
    """Public: which of the next days are open, matching what the booking page shows."""

    def get(self, request):
        today = timezone.localdate()
        raw = request.GET.get('days', '')
        days = int(raw) if raw.isascii() and raw.isdigit() and len(raw) < 5 else 3
        days = min(max(days, 1), 14)
        # Effective availability per date: dated override wins, else weekly template.
        rows = []
        for i in range(days):
            d = today + timedelta(days=i)
            s = effective_schedule(d)
            if s:
                rows.append({'day': d.isoformat(), 'opens': s.opens.strftime('%H:%M:%S'),
                             'closes': s.closes.strftime('%H:%M:%S'), 'closed': s.closed})
        return Response(rows)


class Availability(APIView):
    def get(self, request):
        day = _parse_day(request.GET.get('day'))
        service = _active_service(request.GET.get('service', ''))
        if not day or not service:
            return Response({'slots': []})
        slots = available(service, day)
        return Response({'slots': [s.isoformat() for s in slots]})


class BookingCreate(APIView):
    def post(self, request):
        service = _active_service(request.data.get('service', ''))
        start = _parse_start(request.data.get('start'))
        if not service or not start:
            return Response({'error': 'اختار الخدمة واليوم والميعاد من جديد.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            booking = reserve(service=service, start=start, name=_text(request.data.get('name')), phone=_text(request.data.get('phone')))
        except RuleError as exc:
            return _error(exc)
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class BookingLookup(APIView):
    """Guest finds their booking with code + phone. Limited per web session,
    same 10 attempts / 15 minute lockout policy as the monolith."""

    LOCK_AFTER = 10
    LOCK_MINUTES = 15

    def post(self, request):
        client_key = str(request.data.get('client_key', ''))[:60] or 'unknown'
        with transaction.atomic():
            guard, _ = LookupGuard.objects.get_or_create(key='lookup:' + client_key)
            guard = LookupGuard.objects.select_for_update().get(pk=guard.pk)
            if guard.locked_until and guard.locked_until > timezone.now():
                return _error(RuleError('محاولات كتير. جرّب بعد شوية.'))
            if guard.locked_until:
                guard.failures = 0
                guard.locked_until = None
            booking = _guest_booking(request.data.get('code'), request.data.get('phone'))
            if booking:
                guard.failures = 0
                guard.locked_until = None
                guard.save()
                return Response(BookingSerializer(booking).data)
            guard.failures += 1
            if guard.failures >= self.LOCK_AFTER:
                guard.locked_until = timezone.now() + timedelta(minutes=self.LOCK_MINUTES)
                guard.failures = 0
                security_log.warning('event=lookup_locked minutes=%s', self.LOCK_MINUTES)
            guard.save()
        return Response({'error': 'ملقيناش حجز بالبيانات دي.'}, status=status.HTTP_404_NOT_FOUND)


class GuestBookingAvailability(APIView):
    def post(self, request, code):
        booking = _guest_booking(code, request.data.get('phone'))
        if not booking:
            return Response({'error': 'ملقيناش حجز بالبيانات دي.'}, status=status.HTTP_404_NOT_FOUND)
        day = _parse_day(request.data.get('day'))
        if not day:
            return Response({'slots': []})
        service = booking.service
        service.duration = booking.duration
        slots = available(service, day, exclude=booking)
        return Response({'slots': [s.isoformat() for s in slots]})


class GuestBookingChange(APIView):
    def post(self, request, code):
        booking = _guest_booking(code, request.data.get('phone'))
        if not booking:
            return Response({'error': 'ملقيناش حجز بالبيانات دي.'}, status=status.HTTP_404_NOT_FOUND)
        start = _parse_start(request.data.get('start'))
        if not start:
            return Response({'error': 'اختار الخدمة واليوم والميعاد من جديد.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            booking = reserve(service=booking.service, start=start, name=booking.name, phone=booking.phone, booking=booking)
        except RuleError as exc:
            return _error(exc)
        return Response(BookingSerializer(booking).data)


class GuestBookingCancel(APIView):
    def post(self, request, code):
        booking = _guest_booking(code, request.data.get('phone'))
        if not booking:
            return Response({'error': 'ملقيناش حجز بالبيانات دي.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            set_status(booking, 'cancelled')
        except RuleError as exc:
            return _error(exc)
        return Response(BookingSerializer(booking).data)


class OwnerView(APIView):
    permission_classes = [IsOwnerToken]

    def finalize_response(self, request, response, *args, **kwargs):
        """Security log: who was refused, and what the owner changed. Never the token or customer data."""
        response = super().finalize_response(request, response, *args, **kwargs)
        event = {403: 'owner_denied', 503: 'owner_check_unavailable'}.get(response.status_code)
        if event:
            security_log.warning('event=%s method=%s path=%s', event, request.method, request.path)
        elif request.method != 'GET':
            security_log.info('event=owner_change method=%s path=%s status=%s', request.method, request.path, response.status_code)
        return response


class OwnerBookingList(OwnerView):
    def get(self, request):
        selected = request.GET.get('view', 'today')
        qs = Booking.objects.select_related('service')
        if selected != 'all':
            qs = qs.filter(start__date=timezone.localdate() + timedelta(days=1 if selected == 'tomorrow' else 0))
        return Response(BookingSerializer(qs, many=True).data)

    def post(self, request):
        service = _active_service(request.data.get('service', ''))
        start = _parse_start(request.data.get('start'))
        if not service or not start:
            return Response({'error': 'اختار الخدمة واليوم والميعاد من جديد.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            booking = reserve(service=service, start=start, name=_text(request.data.get('name')), phone=_text(request.data.get('phone')), owner=True)
        except RuleError as exc:
            return _error(exc)
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class OwnerBookingDetail(OwnerView):
    def get(self, request, pk):
        return Response(BookingSerializer(get_object_or_404(Booking, pk=pk)).data)


class OwnerBookingChange(OwnerView):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)
        start = _parse_start(request.data.get('start'))
        if not start:
            return Response({'error': 'اختار الخدمة واليوم والميعاد من جديد.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            booking = reserve(service=booking.service, start=start, name=booking.name, phone=booking.phone, booking=booking, owner=True)
        except RuleError as exc:
            return _error(exc)
        return Response(BookingSerializer(booking).data)


class OwnerBookingStatus(OwnerView):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)
        try:
            set_status(booking, str(request.data.get('status', '')), owner=True)
        except RuleError as exc:
            return _error(exc)
        return Response(BookingSerializer(booking).data)


class OwnerBookingAvailability(OwnerView):
    def get(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)
        day = _parse_day(request.GET.get('day'))
        if not day:
            return Response({'slots': []})
        service = booking.service
        service.duration = booking.duration
        slots = available(service, day, exclude=booking)
        return Response({'slots': [s.isoformat() for s in slots]})


class OwnerScheduleList(OwnerView):
    def get(self, request):
        schedules = Schedule.objects.filter(day__gte=timezone.localdate())[:30]
        return Response(ScheduleSerializer(schedules, many=True).data)

    def post(self, request):
        day = _parse_day(request.data.get('day'))
        try:
            opens = _parse_time(request.data.get('opens'))
            closes = _parse_time(request.data.get('closes'))
        except (ValueError, TypeError):
            return Response({'error': 'حدد الساعات بالدقيقة من غير ثواني.'}, status=status.HTTP_400_BAD_REQUEST)
        if not day:
            return Response({'error': 'اختار اليوم.'}, status=status.HTTP_400_BAD_REQUEST)
        closed = _parse_flag(request.data.get('closed'))
        try:
            schedule = save_schedule(day, opens, closes, closed)
        except RuleError as exc:
            return _error(exc)
        return Response(ScheduleSerializer(schedule).data)


class OwnerWeekly(OwnerView):
    """Recurring weekly template. Per-date Schedule rows always take priority."""

    def get(self, request):
        return Response(WeeklyHoursSerializer(WeeklyHours.objects.all(), many=True).data)

    def post(self, request):
        rows = []
        seen = set()
        days = request.data.get('days')
        for raw in days if isinstance(days, list) else []:
            try:
                weekday = int(raw.get('weekday'))
                opens = _parse_time(raw.get('opens'))
                closes = _parse_time(raw.get('closes'))
            except (ValueError, TypeError, AttributeError):
                return Response({'error': 'حدد الساعات بالدقيقة من غير ثواني.'}, status=status.HTTP_400_BAD_REQUEST)
            if weekday < 0 or weekday > 6 or weekday in seen:
                return Response({'error': 'أيام الأسبوع مش مظبوطة.'}, status=status.HTTP_400_BAD_REQUEST)
            seen.add(weekday)
            rows.append({'weekday': weekday, 'opens': opens, 'closes': closes, 'closed': _parse_flag(raw.get('closed'))})
        if len(rows) != 7:
            return Response({'error': 'احفظ أيام الأسبوع السبعة مع بعض.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            save_weekly(rows)
        except RuleError as exc:
            return _error(exc)
        return Response(WeeklyHoursSerializer(WeeklyHours.objects.all(), many=True).data)


class OwnerServiceList(OwnerView):
    def get(self, request):
        return Response(ServiceSerializer(Service.objects.all(), many=True).data)

    def post(self, request):
        serializer = ServiceSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': 'راجع بيانات الخدمة.', 'fields': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class OwnerServiceDetail(OwnerView):
    def patch(self, request, pk):
        service = get_object_or_404(Service, pk=pk)
        serializer = ServiceSerializer(service, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({'error': 'راجع بيانات الخدمة.', 'fields': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)


class OwnerBlockList(OwnerView):
    def get(self, request):
        blocks = Block.objects.filter(end__gte=timezone.now()).order_by('start')
        return Response(BlockSerializer(blocks, many=True).data)

    def post(self, request):
        day = _parse_day(request.data.get('day'))
        try:
            start_t = _parse_time(request.data.get('start'))
            end_t = _parse_time(request.data.get('end'))
        except (ValueError, TypeError):
            return Response({'error': 'حدد الفترة بالدقيقة من غير ثواني.'}, status=status.HTTP_400_BAD_REQUEST)
        if not day:
            return Response({'error': 'اختار اليوم.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            block = add_block(day, local_dt(day, start_t), local_dt(day, end_t))
        except RuleError as exc:
            return _error(exc)
        return Response(BlockSerializer(block).data, status=status.HTTP_201_CREATED)


class OwnerBlockRemove(OwnerView):
    def post(self, request, pk):
        get_object_or_404(Block, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OwnerShopUpdate(OwnerView):
    def patch(self, request):
        shop, _ = Shop.objects.get_or_create(pk=1)
        serializer = ShopSerializer(shop, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response({'error': 'راجع بيانات المحل.', 'fields': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)
