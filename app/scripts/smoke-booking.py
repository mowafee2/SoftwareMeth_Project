#!/usr/bin/env python3
"""smoke-booking.py - end-to-end booking check through the gateway, fictional data only.

Steps: list services -> find the latest bookable slot -> book it as customer A (expect 201)
-> try the SAME slot as a different customer B (expect rejection, HTTP 400)
-> look up A's booking with code+phone -> cancel it (cleanup, frees the slot).
Needs the demo seed (SEED_DEMO=true) or at least one active service and weekly hours.
Usage: python3 scripts/smoke-booking.py [base-url]   (default http://127.0.0.1:8000)
Exit 0 = every step behaved as expected; 1 = first deviation, with the reason printed.
"""
import json
import random
import sys
import urllib.error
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


def expect(label, got, want):
    if got != want:
        fail(f'{label}: expected HTTP {want}, got {got}')
    print(f'  ok  {label} -> {got}')


run = random.randint(10_000_000, 99_999_999)
phone_a, phone_b = f'010{run}', f'011{run}'  # fictional, never real customers

status, services = call('GET', '/api/booking/services/')
expect('list services', status, 200)
if not services:
    fail('no active services: start with SEED_DEMO=true or create one as the owner')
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
    fail('no available slot in the booking window')
print(f'  using slot {slot}')

status, booking = call('POST', '/api/booking/bookings/', {'service': service, 'start': slot, 'name': f'Smoke A {run}', 'phone': phone_a})
expect('customer A books the slot', status, 201)

status, body = call('POST', '/api/booking/bookings/', {'service': service, 'start': slot, 'name': f'Smoke B {run}', 'phone': phone_b})
expect('customer B, same slot, is rejected', status, 400)

status, found = call('POST', '/api/booking/bookings/lookup/', {'code': booking['code'], 'phone': phone_a, 'client_key': f'smoke-{run}'})
expect('lookup with code + phone', status, 200)

status, _ = call('POST', f"/api/booking/bookings/{booking['code']}/cancel/", {'phone': phone_a})
expect('cleanup: cancel booking A', status, 200)

print('SMOKE-BOOKING OK: book -> conflict -> lookup -> cancel behaved as specified')
