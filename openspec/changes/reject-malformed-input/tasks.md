# Tasks
- [x] Explore: send malformed input to every endpoint, record the 500s
- [x] Specify: `specs/booking/spec.md`
- [x] Apply: `booking-api/booking/{views,serializers,domain}.py`, `identity-api/accounts/views.py`, `web/pages/views.py`, logging in the three `settings.py`
- [x] Verify: `booking/test_security.py`, `accounts/test_security.py`, `web/pages/tests.py`; failed before the change, pass after it
- [ ] Review (YOURS): read the diff in a pull request, run the tests yourself
- [ ] Archive (after Review): `openspec archive reject-malformed-input`, record the decision in `portfolio/checkpoint-c.md`
