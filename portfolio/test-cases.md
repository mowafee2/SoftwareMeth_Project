# Test cases: complete list

112 automated tests, 7 alert-rule tests, 5 checks on a running system. `app/scripts/check-test-list.py` fails in CI when a
test exists in the code and is missing here (or the other way round), so this list cannot silently become a sample.

Levels: **U** unit (one rule, no database), **I** integration (API or domain with a database), **C** concurrency (parallel
transactions on real PostgreSQL), **S** system (running containers). Last full run: `evidence/full-tests-2026-12-25.txt`.

## booking-api: rules (`booking/tests.py`, BookingTests) - I
| Test | Expected result |
|---|---|
| `test_booking_persists_with_minute_database_claims` | booking stored; one occupancy row per minute |
| `test_overlap_rejected_even_different_duration` | overlapping booking refused, also with another service length |
| `test_unique_constraint_enforced_without_domain` | the database alone refuses a second claim on a minute |
| `test_adjacent_allowed` | a booking may start when the previous one ends |
| `test_window_fixed_two_days` | only today and the next two days are bookable |
| `test_day_off_and_missing_day_rejected` | closed day and day without hours refused |
| `test_duration_end_boundary_and_grid` | must end before closing and start on the slot grid |
| `test_cancel_releases_slot` | cancelled slot is free again |
| `test_atomic_failed_move_preserves_old_reservation` | a refused move leaves the old booking untouched |
| `test_move_preserves_price_duration_snapshot` | moving keeps the original price and duration |
| `test_change_cutoff` | guest change refused less than 2 hours before |
| `test_exact_cutoff_allowed` | exactly 2 hours before is still allowed |
| `test_completed_and_no_show_cannot_be_future` | a future visit cannot be marked done or missed |
| `test_hours_conflict_rejects_without_cancelling` | hours that cut a booking are refused; booking stays |
| `test_owner_hours_immediately_drive_availability` | new hours show in the free slots at once |
| `test_block_conflict_and_release` | a block cannot cover a booking; removing it frees the time |
| `test_phone_validation_and_normalization` | only Egyptian mobile numbers; formats normalised |
| `test_disabled_service_prevents_new_booking` | inactive service cannot be booked |
| `test_second_booking_same_phone_same_day_rejected` | one booking per phone per day |
| `test_second_booking_same_name_same_day_rejected` | one booking per name per day |
| `test_same_person_other_day_allowed` | the same person may book another day |
| `test_duplicate_match_normalizes_name_and_phone` | spaces, case and digit style do not dodge the rule |
| `test_cancelled_booking_frees_the_day` | after cancelling, the person may book that day again |
| `test_no_show_and_completed_still_count` | a finished or missed visit still counts for the day |
| `test_owner_manual_booking_also_blocked` | the rule also applies to bookings by the owner |
| `test_edit_same_day_excludes_itself` | moving a booking within its day is not a duplicate |
| `test_edit_onto_day_with_own_other_booking_rejected` | moving to a day with another own booking refused |

## booking-api: API (`booking/tests.py`, ApiTests, WeeklyHoursTests, WeeklyApiTests) - I
| Test | Expected result |
|---|---|
| `test_guest_booking_flow_over_api` | 201, then 400 for the same slot |
| `test_duplicate_person_same_day_rejected_over_api` | 400 with the one-per-day message |
| `test_public_lists_hide_inactive_and_expose_hours` | inactive services hidden; hours and slots visible |
| `test_lookup_requires_code_and_phone_and_is_limited` | wrong phone 404; 10 failures lock for 15 minutes |
| `test_guest_change_and_cancel_with_cutoff` | change and cancel work; wrong phone 404 |
| `test_owner_endpoints_require_verified_token` | 403 without or with a bad token; 200 with a good one |
| `test_owner_manual_booking_and_status_over_api` | owner books and cancels |
| `test_owner_schedule_conflict_rejected_over_api` | 400; hours and booking unchanged |
| `test_owner_hours_and_block_flow_over_api` | hours, block, overlapping block refused, unblock |
| `test_weekly_template_drives_availability` | days without own hours follow the weekly template |
| `test_dated_override_beats_weekly` | a dated exception wins over the template |
| `test_weekly_closed_weekday_not_bookable` | weekly day off is not bookable |
| `test_weekly_save_refused_when_cutting_existing_booking` | refused; template unchanged |
| `test_weekly_save_ignores_dates_with_dated_overrides` | dated days do not block a template change |
| `test_block_on_weekly_day_snapshots_template` | blocking a template day fixes that day's hours |
| `test_seed_preserves_existing_data_and_skips_weekly` | demo data never changes an existing shop |
| `test_seed_creates_weekly_only_on_fresh_install` | a new install gets the 7-day template |
| `test_owner_weekly_roundtrip_over_api` | template saved, read back, visible to guests |
| `test_owner_weekly_requires_token` | denied without a token |

## booking-api: parallel requests (ConcurrencyTests, ScheduleEditRaceTests) - C
| Test | Expected result |
|---|---|
| `test_two_parallel_requests_only_one_wins` | two customers, same slot: 1 accepted, 60 minutes claimed |
| `test_parallel_overlapping_but_not_identical_slots_only_one_wins` | partial overlap: 1 accepted |
| `test_control_parallel_different_slots_both_succeed` | control: no overlap, both accepted |
| `test_parallel_same_person_same_slot_only_one_wins` | same person twice: 1 accepted |
| `test_parallel_same_person_different_slots_only_one_wins` | same person, two slots, same day: 1 accepted |
| `test_booking_first_then_day_shortened` | booking kept, change of hours refused |
| `test_day_shortened_first_then_booking` | hours changed, booking refused |
| `test_booking_first_then_week_shortened` | booking kept, template change refused |
| `test_week_shortened_first_then_booking` | template changed, booking refused |

## booking-api: security (`booking/test_security.py`) - I
| Test | Expected result |
|---|---|
| `test_matrix_covers_every_owner_route` | every owner route is in the access matrix below |
| `test_every_owner_endpoint_denies_without_a_verified_token` | 17 calls x 3 bad credentials: 403, no data changed |
| `test_every_owner_endpoint_fails_closed_when_identity_is_down` | 17 calls: 503, no data changed |
| `test_every_owner_endpoint_works_with_a_verified_token` | 17 calls: the documented success status |
| `test_wrong_phone_or_code_gives_the_same_404_and_changes_nothing` | the answer does not tell which half was right |
| `test_public_endpoints_refuse_unusable_input` | 400 or 404, never 500; nothing stored |
| `test_public_reads_ignore_unusable_parameters` | 200 with defaults or an empty list |
| `test_owner_endpoints_refuse_unusable_input` | 400 for impossible hours, prices, durations |
| `test_closed_flag_sent_as_text_false_does_not_close_the_day` | the text "false" means open |
| `test_phone_accepts_arabic_digits_but_stores_only_ascii` | Arabic digits converted; other scripts refused |
| `test_denied_owner_request_is_logged_without_the_token` | log line exists; token is not in it |
| `test_owner_change_is_logged` | method, path and status are logged |
| `test_lookup_lockout_is_logged_without_personal_data` | log line exists; phone is not in it |

## identity-api (`accounts/tests.py`, `accounts/test_security.py`) - I
| Test | Expected result |
|---|---|
| `test_login_issues_usable_token` | token verifies; only its hash is stored |
| `test_wrong_password_and_unknown_or_revoked_token` | 401 in all three cases |
| `test_expired_token_rejected` | 401 |
| `test_nonstaff_user_cannot_get_owner_token` | 401 |
| `test_ten_failures_lock_and_expiry` | locked 15 minutes, even for the right password; then reset |
| `test_password_change_revokes_other_tokens` | other sessions end; old password stops working |
| `test_password_change_rejects_wrong_current_and_weak_new` | 400; 401 without a token |
| `test_unusable_bodies_are_refused` | 400, never 500 |
| `test_token_endpoints_deny_without_a_valid_token` | verify and password 401; logout says nothing |
| `test_token_stops_working_when_the_account_loses_owner_rights` | 401 at the next request |
| `test_login_events_are_logged_without_secrets` | login, failure, lock and logout logged; no password or token |

## web (`pages/tests.py`; the two APIs are replaced by stand-ins) - I
| Test | Expected result |
|---|---|
| `test_public_pages_render` | 200 |
| `test_owner_pages_redirect_when_logged_out` | redirect to login |
| `test_csrf_enforced_on_posts` | 403 without the CSRF token |
| `test_get_mutation_rejected` | cancel by GET is 405 |
| `test_home_shows_services_and_hours` | both visible |
| `test_booking_page_escapes_and_renders` | text is escaped, not run as HTML |
| `test_api_outage_renders_home_with_message` | page with a message, not a crash |
| `test_unusable_booking_parameters_do_not_crash_the_page` | 200 for impossible service or date |
| `test_create_booking_stores_session_and_detail_renders` | booking details shown after booking |
| `test_lookup_wrong_then_right` | error, then the booking |
| `test_booking_name_html_escaped` | a name with HTML is shown as text |
| `test_cancel_requires_confirm` | nothing cancelled without confirmation |
| `test_login_stores_token_and_dashboard_renders` | owner sees the dashboard |
| `test_rejected_token_logs_owner_out` | back to login |
| `test_logout_revokes_and_clears` | token revoked, session empty |
| `test_owner_hours_conflict_message` | the reason is shown |
| `test_password_change_calls_identity` | request reaches identity-api |
| `test_owner_token_never_in_session_cookie` | token stays on the server |
| `test_interfaces_stay_separate_after_login` | customer pages show no owner links |
| `test_login_page_has_no_customer_navigation` | as named |
| `test_customer_pages_have_no_owner_login_entry` | as named |
| `test_dayparts_and_12hour` (U) | times in Arabic 12-hour words |
| `test_dashboard_api_error_renders_503_not_redirect_loop` | 503 page |
| `test_hours_page_renders_weekly_grid` | seven days shown |
| `test_weekly_save_posts_all_seven_days` | all seven sent |
| `test_weekly_save_error_shown_not_raised` | the reason is shown |
| `test_confirmed_booking_is_counted_as_confirmed` | counted once, as confirmed |
| `test_rule_refusal_is_counted_as_refused_not_failed` | a refusal with a reason is a good outcome |
| `test_outage_timeout_and_crash_are_counted_as_failed` | page answers 200, journey counted as failed |
| `test_complete_outage_of_booking_api_is_counted_as_failed` | also when the service list cannot be read |

`test_two_workers_report_one_consistent_total` runs once in **each** of the three services: 41 requests to two real worker
processes are counted as 41, and the metrics are not reachable on the public port.

## Checks on a running system - S
| Check | Expected result | Where it runs |
|---|---|---|
| `mutation-check.sh` | the double-booking test fails when the protection is removed | CI job `test` |
| `smoke-gateway.sh` | a browser-like POST passes the gateway and CSRF | CI, every deployment |
| `smoke-read.sh` | both databases answer; owner data is closed | CI, every deployment |
| `smoke-booking.py` | a guest books on the website and sees the code; then conflict, lookup, cancel | CI, every deployment |
| `restore-drill.sh` | a backup restores with equal row counts | CI |
| `monitoring/local/alerts_test.yml` (7 tests) | healthy system and refused bookings: silence; failed booking, missed objective, stopped service, first 5xx, wrong passwords (also after a restart): alert | CI job `security` |

## Access matrix (endpoint x caller)
| Endpoint | Anyone | Guest with code + phone | Owner token |
|---|---|---|---|
| `GET services, shop, schedules, availability` | 200 | 200 | 200 |
| `POST bookings/` | 201 / 400 | same | same |
| `POST bookings/lookup/`, `bookings/<code>/{availability,change,cancel}/` | 404 | allowed | no special right: needs code + phone |
| all 17 owner calls | 403 | 403 | allowed |
| identity `verify/`, `password/` | 401 | 401 | allowed |

## Missing test cases, why, and the risk that stays
| Missing | Why | Remaining risk |
|---|---|---|
| Real browser test of the pages and `app.js` | needs a browser tool in CI; the pages are tested through HTTP | a script error that breaks a button is found by hand only |
| A migration that old code cannot read | no such migration exists yet; the pause was tested with a harmless one | the decision then depends on a person reading `runbook.md` correctly |
| Load test (many guests at once) | no real traffic numbers to test against | unknown behaviour under load |
| More than two parallel bookings; block or cancel racing a booking | the unique minute protects these at database level, but no test shows it | an unexpected message or a wait; a double booking stays impossible while the constraint exists |
| Clock change (daylight saving in Cairo) | needs a controllable clock in the domain code | not examined; a wrong slot around the change is possible |
| Upgrade from an older database with real data | there is one migration history and no old installation | a failed upgrade; the backup before each deployment is the safety net |
| Dynamic security scan (for example OWASP ZAP) | not set up | missing headers or a server misconfiguration could stay unnoticed |
| Full Kubernetes monitoring in `monitoring/` | outside the course scope of this branch | those files may be outdated |
