# Design: close the schedule-edit race

- **Lock order, everywhere:** the dated `Schedule` row if it exists, otherwise the `WeeklyHours` row, then the booking. `save_schedule` takes the weekly row before it creates or changes the dated row. No path that holds a dated row asks for a weekly one, so two paths cannot wait for each other.
- **Read again after waiting:** the owner may have created the dated row while the booking waited for the weekly lock.
- **`save_weekly` locks all seven rows in weekday order before it checks for conflicts.** Before, it checked first and locked later.
- **Cost:** bookings on the same weekday wait for each other for a few milliseconds. They already did.

Alternative rejected: serializable transactions. They need retry logic in every caller and protect more than this problem needs.

The test stops the first writer just before its commit, so the dangerous order happens every time instead of by luck.
