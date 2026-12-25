#!/usr/bin/env python3
"""smoke-booking.py - follow one whole guest journey through the gateway, fictional data only.

Steps: list services -> find the latest bookable slot -> book it as customer A on the website, form and all (expect the confirmation page with a code)
-> try the SAME slot as a different customer B (expect rejection, HTTP 400)
-> look up A's booking with code+phone -> cancel it (cleanup, frees the slot).
Needs the demo seed (SEED_DEMO=true) or at least one active service and weekly hours.
Usage: python3 scripts/smoke-booking.py [base-url]   (default http://127.0.0.1:8000)
Exit 0 = every step behaved as expected; 1 = first deviation, with the reason printed;
3 = nothing to book (no service or no free slot), so the journey was NOT checked.
On a live system it leaves one cancelled booking named "Smoke ..." in the owner's list.
"""
import http.cookiejar
import json
import random
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000').rstrip('/')


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors='replace')[:200]
    except urllib.error.URLError as e:
        fail(f'cannot reach {BASE}: {e.reason}')


def fail(msg):
    print(f'SMOKE-BOOKING FAIL: {msg}')
    sys.exit(1)


def not_checked(msg):
    print(f'SMOKE-BOOKING NOT CHECKED: {msg}')
    sys.exit(3)


def book_on_website(service, day, start, name, phone):
    """Do what a browser does: open the page, submit its form, follow the redirect. Returns the booking code."""
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    url = f'{BASE}/book/?' + urllib.parse.urlencode({'service': service, 'day': day})
    try:
        page = browser.open(url, timeout=15).read().decode()
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)
        if not token:
            fail('the booking page has no form')
        form = {'csrfmiddlewaretoken': token[1], 'service': service, 'day': day, 'start': start, 'name': name, 'phone': phone}
        request = urllib.request.Request(BASE + '/book/', urllib.parse.urlencode(form).encode(), {'Origin': BASE, 'Referer': url})
        with browser.open(request, timeout=15) as r:
            where, page = r.url, r.read().decode()
    except urllib.error.HTTPError as e:
        fail(f'website booking: HTTP {e.code} at {e.url}')
    except urllib.error.URLError as e:
        fail(f'website booking: {e.reason}')
    code = re.search(r'\b[0-9A-F]{24}\b', page)
    if not where.endswith('/manage/booking/') or not code:
        fail('the guest did not reach the confirmation page with a booking code')
    return code[0]


def expect(label, got, want):
    if got != want:
        fail(f'{label}: expected HTTP {want}, got {got}')
    print(f'  ok  {label} -> {got}')


run = random.randint(10_000_000, 99_999_999)
phone_a, phone_b = f'010{run}', f'011{run}'  # fictional, never real customers

status, services = call('GET', '/api/booking/services/')
expect('list services', status, 200)
if not services:
    not_checked('no active services: start with SEED_DEMO=true or create one as the owner')
service = services[0]['pk'] if 'pk' in services[0] else services[0]['id']

status, schedules = call('GET', '/api/booking/schedules/?days=3')
expect('list schedules', status, 200)
slot = None
for sched in reversed(schedules):  # latest day first: the 2-hour change cutoff will not block cleanup
    if sched.get('closed'):
        continue
    status, avail = call('GET', f"/api/booking/availability/?day={sched['day']}&service={service}")
    expect(f"availability {sched['day']}", status, 200)
    if avail['slots']:
        slot = avail['slots'][-1]
        break
if not slot:
    not_checked('no available slot in the booking window')
print(f'  using slot {slot}')

code = book_on_website(service, sched['day'], slot, f'Smoke A {run}', phone_a)
print('  ok  customer A books on the website and sees the code')

status, body = call('POST', '/api/booking/bookings/', {'service': service, 'start': slot, 'name': f'Smoke B {run}', 'phone': phone_b})
expect('customer B, same slot, is rejected', status, 400)

status, found = call('POST', '/api/booking/bookings/lookup/', {'code': code, 'phone': phone_a, 'client_key': f'smoke-{run}'})
expect('lookup with code + phone', status, 200)

status, _ = call('POST', f'/api/booking/bookings/{code}/cancel/', {'phone': phone_a})
expect('cleanup: cancel booking A', status, 200)

print('SMOKE-BOOKING OK: book -> conflict -> lookup -> cancel behaved as specified')
