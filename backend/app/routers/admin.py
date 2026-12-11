from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import notifications
from ..config import settings
from ..database import get_db
from ..models import Book, Loan, User
from ..reminders import send_due_reminders
from ..schemas import LibrarianIn, PasswordIn, StatsOut, UserOut
from ..security import admin_user, hash_password
from ..utils import today_local

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db), _: User = Depends(admin_user)):
    today = today_local(settings.timezone)
    soon = today + timedelta(days=settings.reminder_days_before)
    open_filter = Loan.returned_at.is_(None)

    titles = db.scalar(select(func.count(Book.id))) or 0
    total_copies = db.scalar(select(func.coalesce(func.sum(Book.total_copies), 0))) or 0
    ever = db.scalar(select(func.count(Loan.id))) or 0
    out = db.scalar(select(func.count(Loan.id)).where(open_filter)) or 0
    returned = ever - out
    overdue = db.scalar(select(func.count(Loan.id)).where(open_filter, Loan.due_date < today)) or 0
    due_soon = db.scalar(select(func.count(Loan.id)).where(open_filter, Loan.due_date >= today, Loan.due_date <= soon)) or 0
    return StatsOut(
        titles=titles, total_copies=total_copies, total_borrowed_ever=ever, currently_borrowed=out,
        remaining_in_library=max(total_copies - out, 0), returned=returned, overdue=overdue, due_soon=due_soon,
    )


@router.get("/channels")
def channels(_: User = Depends(admin_user)):
    """Which reminder channels are set up on the server (no secrets are returned)."""
    return {
        "email": notifications.email_ready(),
        "sms": notifications.sms_ready(),
        "whatsapp": notifications.whatsapp_ready(),
        "reminders_enabled": settings.reminders_enabled,
        "days_before": settings.reminder_days_before,
    }


@router.post("/reminders/run")
def run_reminders_now(_: User = Depends(admin_user)):
    return {"reminded": send_due_reminders()}


@router.get("/librarians", response_model=list[UserOut])
def list_librarians(db: Session = Depends(get_db), _: User = Depends(admin_user)):
    return db.scalars(select(User).where(User.role == "LIBRARIAN").order_by(User.full_name)).all()


@router.post("/librarians", response_model=UserOut, status_code=201)
def create_librarian(data: LibrarianIn, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    user = User(full_name=data.full_name, username=data.username, password_hash=hash_password(data.password), role="LIBRARIAN")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That username is already taken.")
    return user


def _librarian(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None or user.role != "LIBRARIAN":
        raise HTTPException(status_code=404, detail="Librarian not found.")
    return user


@router.post("/librarians/{user_id}/toggle", response_model=UserOut)
def toggle_librarian(user_id: int, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    user = _librarian(db, user_id)
    user.is_active = not user.is_active
    db.commit()
    return user


@router.post("/librarians/{user_id}/password", response_model=UserOut)
def reset_librarian_password(user_id: int, data: PasswordIn, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    user = _librarian(db, user_id)
    user.password_hash = hash_password(data.password)
    db.commit()
    return user
