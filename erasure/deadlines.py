"""Response deadlines for UK GDPR / EU GDPR data subject requests.

Under Article 12(3) a controller must respond "without undue delay and in any
event within one month of receipt". The UK ICO counts that month from the day
the request is received to the corresponding calendar date in the next month.
If that date does not exist (e.g. 31 January -> February), the deadline is the
last day of the next month. If the deadline lands on a weekend, the controller
has until the next working day.

For complex or numerous requests the controller may extend by a further two
months (three months in total), but must tell the requester within the first
month.

Bank holidays are not handled yet; see ROADMAP.md.
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta


def add_months(start: date, months: int) -> date:
    """Return the corresponding calendar date ``months`` later, clamped to month end."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))


def next_working_day(day: date) -> date:
    """Move a Saturday or Sunday forward to the following Monday."""
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def response_deadline(received: date, extended: bool = False) -> date:
    """Deadline for a controller's response to a request received on ``received``."""
    months = 3 if extended else 1
    return next_working_day(add_months(received, months))


def days_remaining(deadline: date, today: date | None = None) -> int:
    """Days until ``deadline`` (negative once it has passed)."""
    today = today or date.today()
    return (deadline - today).days


def status_label(deadline: date, today: date | None = None) -> str:
    """Human-readable status for a deadline."""
    remaining = days_remaining(deadline, today)
    if remaining < 0:
        return f"OVERDUE by {-remaining} day{'s' if remaining != -1 else ''}"
    if remaining == 0:
        return "due today"
    if remaining <= 7:
        return f"due soon ({remaining} day{'s' if remaining != 1 else ''})"
    return f"{remaining} days left"
