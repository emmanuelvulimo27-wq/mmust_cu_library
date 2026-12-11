"""Plain helpers with no third-party imports (so they can be tested anywhere)."""
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

_PHONE_RE = re.compile(r"^(?:\+?254|0)([17]\d{8})$")


def _zone(name: str):
    try:
        return ZoneInfo(name)
    except Exception:  # tz database missing: Kenya is UTC+3 all year (no daylight saving)
        return timezone(timedelta(hours=3))


def now_local(tz_name: str = "Africa/Nairobi") -> datetime:
    """Current date and time in the library's timezone, stored without tzinfo."""
    return datetime.now(_zone(tz_name)).replace(tzinfo=None, microsecond=0)


def today_local(tz_name: str = "Africa/Nairobi") -> date:
    return now_local(tz_name).date()


def normalize_phone(raw: str | None) -> str | None:
    """0712345678 / 254712345678 / +254 712 345 678  ->  +254712345678. None if not a Kenyan mobile number."""
    cleaned = re.sub(r"[\s\-()]", "", raw or "")
    match = _PHONE_RE.match(cleaned)
    return "+254" + match.group(1) if match else None


def days_remaining(due: date, today: date) -> int:
    """Positive = days left, 0 = due today, negative = days overdue."""
    return (due - today).days


def loan_status(returned_at: datetime | None, due: date, today: date) -> str:
    if returned_at is not None:
        return "RETURNED"
    return "OVERDUE" if due < today else "BORROWED"


def pretty_date(d: date) -> str:
    return f"{d.day} {d:%B %Y}"
