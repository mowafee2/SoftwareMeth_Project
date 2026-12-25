"""Counts how guests' booking attempts end, as the guest saw it (L19: count outcomes, not healthy processes).

confirmed  the guest saw the booking code
refused    a rule said no, with a reason (slot taken, one booking per day, ...): the system worked
failed     no usable answer: a service was down, too slow or crashed

A timeout counts as failed even if the booking was stored: the guest did not get the code.
Not counted: forms with missing fields (nothing was asked yet), changes, owner bookings, direct API calls.
The target for this measure and the alerts are in monitoring/local/alerts.yml.
"""
from prometheus_client import Counter

_JOURNEYS = Counter('booking_journeys', 'Guest booking attempts by outcome', ['outcome'])
for _outcome in ('confirmed', 'refused', 'failed'):
    _JOURNEYS.labels(_outcome)  # start at 0, so the very first failure is visible as a change


def record(outcome):
    _JOURNEYS.labels(outcome).inc()
