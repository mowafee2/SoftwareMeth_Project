"""Security and robustness tests for the booking API.

Specs: openspec/changes/reject-malformed-input/ and openspec/changes/close-schedule-edit-race/.
Threats and abuse cases these tests belong to: portfolio/security.md.

Expected results come from the specs, not from the code under test:
  - an owner endpoint answers 403 to anyone without a verified token, and changes nothing;
  - input the API cannot use is refused with 400 (404 for an unknown booking), never 500;
  - a booking and a change of opening hours can never both succeed when they contradict each other.
"""
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import requests
from django.db import connections
from django.test import TestCase, TransactionTestCase
from django.urls import get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from . import domain
from .domain import RuleError, add_block, local_dt, phone_number, reserve, save_schedule, save_weekly
from .models import Block, Booking, Schedule, Service, Shop, WeeklyHours
from .tests import require_postgres

API = '/api/booking/'
VERIFY = 'booking.permissions.requests.post'


class Fixture(TestCase):
    def setUp(self):
        # raise_request_exception=False: a crash becomes a 500 response, as a real client would see it.
        self.client = APIClient(raise_request_exception=False)
        self.day = timezone.localdate() + timedelta(days=1)
        self.service = Service.objects.create(name='قص شعر', price=120, duration=30)
        Schedule.objects.create(day=self.day, opens=time(10), closes=time(22))
        self.start = local_dt(self.day, time(12))
        self.booking = reserve(service=self.service, start=self.start, name='زبون', phone='01000000000')
        self.block = add_block(self.day, local_dt(self.day, time(20)), local_dt(self.day, time(21)))

    def body(self, **changes):
        return {'service': self.service.pk, 'start': (self.start + timedelta(hours=1)).isoformat(),
                'name': 'عميل تاني', 'phone': '01100000000', **changes}


class OwnerAccessMatrixTests(Fixture):
    """Every owner endpoint x (no token, wrong scheme, rejected token, identity down, valid token)."""

    def endpoints(self):
        b, day = self.booking.pk, self.day.isoformat()
        week = [{'weekday': i, 'opens': '09:00', 'closes': '23:00', 'closed': False} for i in range(7)]
        return [  # method, path, body, status with a valid token
            ('get', 'owner/bookings/', None, 200),
            ('post', 'owner/bookings/', self.body(), 201),
            ('get', f'owner/bookings/{b}/', None, 200),
            ('post', f'owner/bookings/{b}/change/', {'start': (self.start + timedelta(hours=3)).isoformat()}, 200),
            ('get', f'owner/bookings/{b}/availability/?day={day}', None, 200),
            ('post', f'owner/bookings/{b}/status/', {'status': 'cancelled'}, 200),
            ('get', 'owner/schedules/', None, 200),
            ('post', 'owner/schedules/', {'day': day, 'opens': '09:00', 'closes': '23:00', 'closed': False}, 200),
            ('get', 'owner/weekly/', None, 200),
            ('post', 'owner/weekly/', {'days': week}, 200),
            ('get', 'owner/services/', None, 200),
            ('post', 'owner/services/', {'name': 'خدمة', 'price': '50', 'duration': 30}, 201),
            ('patch', f'owner/services/{self.service.pk}/', {'price': '1'}, 200),
            ('get', 'owner/blocks/', None, 200),
            ('post', 'owner/blocks/', {'day': day, 'start': '18:00', 'end': '19:00'}, 201),
            ('post', f'owner/blocks/{self.block.pk}/remove/', None, 204),
            ('patch', 'owner/shop/', {'name': 'اسم جديد'}, 200),
        ]

    def send(self, method, path, body, **headers):
        return getattr(self.client, method)(API + path, body, format='json' if body is not None else None, **headers)

    def snapshot(self):
        return [list(m.objects.order_by('pk').values()) for m in (Booking, Schedule, WeeklyHours, Service, Block, Shop)]

    def test_matrix_covers_every_owner_route(self):
        """A new owner route that nobody adds to the matrix fails here."""
        routes = {str(p.pattern) for p in get_resolver('booking.urls').url_patterns if '/owner/' in str(p.pattern)}
        used = set()
        for _, path, _, _ in self.endpoints():
            path = path.split('?')[0]
            for pk in (self.booking.pk, self.service.pk, self.block.pk):
                path = path.replace(f'/{pk}/', '/<int:pk>/')
            used.add('api/booking/' + path)
        self.assertEqual(used, routes)

    def test_every_owner_endpoint_denies_without_a_verified_token(self):
        before = self.snapshot()
        with patch(VERIFY) as verify:
            verify.return_value.status_code = 401
            for method, path, body, _ in self.endpoints():
                for case, headers in [('no token', {}), ('wrong scheme', {'HTTP_AUTHORIZATION': 'Basic x'}),
                                      ('rejected token', {'HTTP_AUTHORIZATION': 'Bearer bad'})]:
                    with self.subTest(f'{method} {path} [{case}]'):
                        self.assertEqual(self.send(method, path, body, **headers).status_code, 403)
        self.assertEqual(self.snapshot(), before, 'a denied request changed data')

    def test_every_owner_endpoint_fails_closed_when_identity_is_down(self):
        before = self.snapshot()
        with patch(VERIFY, side_effect=requests.ConnectionError):
            for method, path, body, _ in self.endpoints():
                with self.subTest(f'{method} {path}'):
                    self.assertEqual(self.send(method, path, body, HTTP_AUTHORIZATION='Bearer any').status_code, 503)
        self.assertEqual(self.snapshot(), before)

    def test_every_owner_endpoint_works_with_a_verified_token(self):
        with patch(VERIFY) as verify:
            verify.return_value.status_code = 200
            for method, path, body, expected in self.endpoints():
                with self.subTest(f'{method} {path}'):
                    r = self.send(method, path, body, HTTP_AUTHORIZATION='Bearer good')
                    self.assertEqual(r.status_code, expected, r.content)


class GuestIsolationTests(Fixture):
    """A guest needs BOTH the code and the phone of a booking to see or touch it."""

    def test_wrong_phone_or_code_gives_the_same_404_and_changes_nothing(self):
        code, before = self.booking.code, Booking.objects.values().get(pk=self.booking.pk)
        for action, extra in [('availability', {'day': self.day.isoformat()}),
                              ('change', {'start': (self.start + timedelta(hours=2)).isoformat()}), ('cancel', {})]:
            wrong_phone = self.client.post(f'{API}bookings/{code}/{action}/', {'phone': '01100000000', **extra}, format='json')
            wrong_code = self.client.post(f'{API}bookings/{"0" * 24}/{action}/', {'phone': '01000000000', **extra}, format='json')
            with self.subTest(action):
                self.assertEqual((wrong_phone.status_code, wrong_code.status_code), (404, 404))
                self.assertEqual(wrong_phone.json(), wrong_code.json(), 'the answer reveals which half was right')
        self.assertEqual(Booking.objects.values().get(pk=self.booking.pk), before)


class MalformedInputTests(Fixture):
    def assert_refused(self, method, path, body, expected=(400,), **headers):
        with self.subTest(f'{method} {path} {body!r}'[:140]):
            r = getattr(self.client, method)(API + path, body, format='json', **headers)
            self.assertIn(r.status_code, expected, r.content[:200])

    def test_public_endpoints_refuse_unusable_input(self):
        for body in ([1], 'text', self.body(name='a\x00b'), self.body(name=['x']), self.body(service='²'), self.body(service=None),
                     self.body(start=5), self.body(start='0001-01-01T00:00:00+14:00'),
                     self.body(start='9999-12-31T23:59:00-12:00'), self.body(phone=5), self.body(phone=['01100000000'])):
            self.assert_refused('post', 'bookings/', body)
        self.assertEqual(Booking.objects.count(), 1)
        for body, expected in [([1], 400), ({'code': 5, 'phone': 5}, 404), ({'code': 'a\x00', 'phone': '01000000000'}, 400),
                               ({'code': 'a', 'phone': '01000000000', 'client_key': '\x00'}, 400)]:
            self.assert_refused('post', 'bookings/lookup/', body, (expected,))
        for action in ('availability', 'change', 'cancel'):
            for phone in (1, ['x'], None):
                self.assert_refused('post', f'bookings/{self.booking.code}/{action}/', {'phone': phone}, (404,))
            self.assert_refused('post', f'bookings/%00/{action}/', {'phone': '01000000000'}, (404,))

    def test_public_reads_ignore_unusable_parameters(self):
        for days in ('abc', '', '²', '9' * 5000):
            with self.subTest(days=days[:5]):
                self.assertEqual(self.client.get(f'{API}schedules/', {'days': days}).status_code, 200)
        for params in ({'day': 'x', 'service': '²'}, {'day': '9999-12-31', 'service': self.service.pk}, {'day': '0001-01-01', 'service': self.service.pk}):
            r = self.client.get(f'{API}availability/', params)
            self.assertEqual((r.status_code, r.json()), (200, {'slots': []}))

    def test_owner_endpoints_refuse_unusable_input(self):
        day, auth = self.day.isoformat(), {'HTTP_AUTHORIZATION': 'Bearer good'}
        cases = [('post', 'owner/weekly/', {'days': 5}), ('post', 'owner/weekly/', {'days': [1] * 7}),
                 ('post', 'owner/schedules/', {'day': '9999-12-31', 'opens': '10:00', 'closes': '11:00'}),
                 ('post', 'owner/schedules/', {'day': day, 'opens': '09:00', 'closes': '23:00+03:00'}),
                 ('post', 'owner/blocks/', {'day': day, 'start': '10:00+03:00', 'end': '11:00'}),
                 ('post', 'owner/services/', {'name': 'س', 'price': '-1', 'duration': 30}),
                 ('post', 'owner/services/', {'name': 'س', 'price': '0', 'duration': 30}),
                 ('post', 'owner/services/', {'name': 'س', 'price': '10', 'duration': 14}),
                 ('post', 'owner/services/', {'name': 'س', 'price': '10', 'duration': 481}),
                 ('patch', f'owner/services/{self.service.pk}/', {'price': '0'}), ('patch', 'owner/shop/', [1])]
        with patch(VERIFY) as verify:
            verify.return_value.status_code = 200
            for method, path, body in cases:
                self.assert_refused(method, path, body, **auth)

    def test_closed_flag_sent_as_text_false_does_not_close_the_day(self):
        with patch(VERIFY) as verify:
            verify.return_value.status_code = 200
            r = self.client.post(f'{API}owner/schedules/', {'day': self.day.isoformat(), 'opens': '09:00', 'closes': '23:00', 'closed': 'false'},
                                 format='json', HTTP_AUTHORIZATION='Bearer good')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(Schedule.objects.get(day=self.day).closed)

    def test_phone_accepts_arabic_digits_but_stores_only_ascii(self):
        self.assertEqual(phone_number('٠١٠٠٠٠٠٠٠٠٠'), '01000000000')
        # Other Unicode digits look the same to a reader; storing them would dodge the one-booking-per-phone rule.
        with self.assertRaises(RuleError):
            phone_number('010۰۰۰۰۰۰۰۰')


class SecurityLogTests(Fixture):
    def test_denied_owner_request_is_logged_without_the_token(self):
        with patch(VERIFY) as verify, self.assertLogs('security', 'WARNING') as logs:
            verify.return_value.status_code = 401
            self.client.get(f'{API}owner/bookings/', HTTP_AUTHORIZATION='Bearer secret-value')
        self.assertIn('event=owner_denied', logs.output[0])
        self.assertNotIn('secret-value', ''.join(logs.output))

    def test_owner_change_is_logged(self):
        with patch(VERIFY) as verify, self.assertLogs('security', 'INFO') as logs:
            verify.return_value.status_code = 200
            self.client.patch(f'{API}owner/shop/', {'name': 'اسم'}, format='json', HTTP_AUTHORIZATION='Bearer good')
        self.assertIn('event=owner_change method=PATCH path=/api/booking/owner/shop/ status=200', logs.output[0])

    def test_lookup_lockout_is_logged_without_personal_data(self):
        with self.assertLogs('security', 'WARNING') as logs:
            for _ in range(10):
                self.client.post(f'{API}bookings/lookup/', {'code': 'X', 'phone': '01000000000', 'client_key': 'k'}, format='json')
        self.assertIn('event=lookup_locked', logs.output[0])
        self.assertNotIn('01000000000', ''.join(logs.output))


class ScheduleEditRaceTests(TransactionTestCase):
    """A booking at 20:00 races an owner who shortens the same day to 10:00-18:00.

    The first writer is stopped just before it commits, so the second one always overlaps it: this
    reproduces the dangerous order every time instead of hoping for it. Exactly one may succeed."""

    def setUp(self):
        require_postgres(self)
        self.day = timezone.localdate() + timedelta(days=1)
        for i in range(7):
            WeeklyHours.objects.create(weekday=i, opens=time(10), closes=time(22))
        self.service = Service.objects.create(name='Hair', price=100, duration=60)

    def book(self):
        reserve(service=self.service, start=local_dt(self.day, time(20)), name='Late Guest', phone='01000000001')

    def shorten_day(self):
        save_schedule(self.day, time(10), time(18), False)

    def shorten_week(self):
        save_weekly([{'weekday': i, 'opens': time(10), 'closes': time(18), 'closed': False} for i in range(7)])

    def overlap(self, first, second):
        """Run `first` up to its commit, start `second`, give it time to act, then let `first` commit."""
        at_commit, go = threading.Event(), threading.Event()
        real_atomic = domain.transaction.atomic
        first_thread = []

        class PausingAtomic:
            def __init__(self): self.inner = real_atomic()
            def __enter__(self): return self.inner.__enter__()
            def __exit__(self, *exc):
                if threading.get_ident() in first_thread and exc[0] is None:
                    at_commit.set()
                    go.wait(10)
                return self.inner.__exit__(*exc)

        def run(action, is_first=False):
            if is_first: first_thread.append(threading.get_ident())
            try:
                action()
                return 'ok'
            except RuleError:
                return 'rejected'
            finally:
                connections.close_all()

        with patch.object(domain, 'transaction', SimpleNamespace(atomic=PausingAtomic)), ThreadPoolExecutor(2) as pool:
            a = pool.submit(run, first, True)
            self.assertTrue(at_commit.wait(10))
            b = pool.submit(run, second)
            threading.Event().wait(0.5)   # `second` either finishes now (the bug) or blocks on a row lock
            go.set()
            return a.result(15), b.result(15)

    def assert_consistent(self, results):
        self.assertEqual(results, ('ok', 'rejected'))
        for b in Booking.objects.all():
            hours = domain.effective_schedule(self.day)
            self.assertLessEqual(b.end, local_dt(self.day, hours.closes), 'a confirmed booking lies outside the opening hours')

    def test_booking_first_then_day_shortened(self):
        self.assert_consistent(self.overlap(self.book, self.shorten_day))

    def test_day_shortened_first_then_booking(self):
        self.assert_consistent(self.overlap(self.shorten_day, self.book))

    def test_booking_first_then_week_shortened(self):
        self.assert_consistent(self.overlap(self.book, self.shorten_week))

    def test_week_shortened_first_then_booking(self):
        self.assert_consistent(self.overlap(self.shorten_week, self.book))
