"""Finds loans that are 3 days (or less) from their return date and sends one reminder each."""
import logging
from datetime import timedelta

from sqlalchemy import select, update

from . import notifications
from .config import settings
from .database import SessionLocal
from .models import Loan
from .utils import now_local, today_local

log = logging.getLogger("reminders")


def send_due_reminders() -> int:
    """Returns how many borrowers were reminded. Safe to run as often as you like: nobody is reminded twice."""
    today = today_local(settings.timezone)
    cutoff = today + timedelta(days=settings.reminder_days_before)
    sent = 0
    with SessionLocal() as db:
        loans = db.scalars(
            select(Loan).where(
                Loan.returned_at.is_(None),
                Loan.reminder_sent_at.is_(None),
                Loan.due_date >= today,
                Loan.due_date <= cutoff,
            )
        ).unique().all()

        for loan in loans:
            # Claim the loan first so two runs at the same moment cannot both send
            claimed = db.execute(
                update(Loan).where(Loan.id == loan.id, Loan.reminder_sent_at.is_(None))
                .values(reminder_sent_at=now_local(settings.timezone))
            )
            db.commit()
            if claimed.rowcount == 0:
                continue

            name, book, due = loan.first_name, loan.book.title, loan.due_date
            results = {
                "email": notifications.send_email(loan.email, name, book, due),
                "sms": notifications.send_sms(loan.phone, name, book, due),
                "whatsapp": notifications.send_whatsapp(loan.phone, name, book, due),
            }
            delivered = [channel for channel, ok in results.items() if ok]
            if delivered:
                db.execute(update(Loan).where(Loan.id == loan.id).values(reminder_channels=",".join(delivered)))
                sent += 1
            else:
                # Nothing got through: release it so the next run tries again
                db.execute(update(Loan).where(Loan.id == loan.id).values(reminder_sent_at=None))
                log.warning("Reminder for loan %s could not be delivered on any channel; will retry.", loan.id)
            db.commit()
    log.info("Reminder run finished: %s borrower(s) reminded", sent)
    return sent
