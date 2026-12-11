"""The reminder wording. Stdlib only."""
from datetime import date

from .utils import pretty_date

EMAIL_SUBJECT = "Reminder: please return your MMUST CU Library book"


def reminder_text(name: str, book: str, due: date) -> str:
    return (
        f"Hello {name}, praise God! You're reminded to return the book \"{book}\" you borrowed from "
        f"MMUST CU Library. Please consider returning the book on {pretty_date(due)}. "
        f"You can also renew the book if you're interested in continuing to read it.\n\n"
        f"Be blessed.\n"
        f"Regards,\n"
        f"Bible Study Committee"
    )
