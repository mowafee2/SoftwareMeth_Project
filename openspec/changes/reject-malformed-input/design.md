# Design: refuse malformed input

- **One base class per API** (`APIView` in each `views.py`) checks what every endpoint needs: the body is an object and has no NUL character. A per-view check would be forgotten on the next endpoint.
- **Permission check first, body check second**, so a stranger always gets 403 and learns nothing about the input rules.
- **Small parsers for dates, times, flags and ids** (`_parse_day`, `_parse_time`, `_parse_flag`, `_active_service`) replace repeated conversions that each missed a case.
- **Service limits are repeated in the serializer** (price > 0, 15 to 480 minutes). The database constraint stays the authority; the copy exists only to give a reason. If one changes, change both.

Alternative rejected: catch every exception and answer 400. It would also hide real bugs.
