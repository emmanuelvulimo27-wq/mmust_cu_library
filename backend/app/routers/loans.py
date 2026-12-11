import threading
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Book, Loan, User
from ..schemas import BorrowIn, LoanListOut, LoanOut
from ..security import staff_user
from ..utils import days_remaining, loan_status, now_local, pretty_date, today_local

router = APIRouter(prefix="/api/loans", tags=["loans"])

# One borrow at a time, so two librarians can never hand out the last copy together
_BORROW_LOCK = threading.Lock()


def to_out(loan: Loan, today) -> LoanOut:
    status = loan_status(loan.returned_at, loan.due_date, today)
    returned = loan.returned_at is not None
    return LoanOut(
        id=loan.id, first_name=loan.first_name, last_name=loan.last_name,
        borrower_name=f"{loan.first_name} {loan.last_name}",
        phone=loan.phone, email=loan.email, book_id=loan.book_id, book_title=loan.book.title,
        borrowed_at=loan.borrowed_at, due_date=loan.due_date, returned_at=loan.returned_at,
        days_remaining=None if returned else days_remaining(loan.due_date, today),
        status=status, renewals=loan.renewals,
        can_renew=(not returned) and loan.renewals < settings.max_renewals,
        reminder_sent=loan.reminder_sent_at is not None,
    )


@router.post("", response_model=LoanOut, status_code=201)
def borrow(data: BorrowIn, db: Session = Depends(get_db), user: User = Depends(staff_user)):
    email = str(data.email).lower()
    with _BORROW_LOCK:
        # 1. Someone who has not returned their previous book cannot borrow another
        open_loan = db.scalars(
            select(Loan).where(Loan.returned_at.is_(None), or_(Loan.phone == data.phone, func.lower(Loan.email) == email)).limit(1)
        ).first()
        if open_loan is not None:
            raise HTTPException(
                status_code=409,
                detail=(f"{open_loan.first_name} {open_loan.last_name} has not returned \"{open_loan.book.title}\" "
                        f"(due {pretty_date(open_loan.due_date)}). The previous book must be returned first."),
            )

        # 2. The book must exist and have a free copy (row is locked on databases that support it)
        book = db.scalar(select(Book).where(Book.id == data.book_id).with_for_update())
        if book is None:
            raise HTTPException(status_code=404, detail="Book not found.")
        out = db.scalar(select(func.count(Loan.id)).where(Loan.book_id == book.id, Loan.returned_at.is_(None))) or 0
        if out >= book.total_copies:
            raise HTTPException(status_code=409, detail=f"No copy of \"{book.title}\" is available right now.")

        # 3. Date and time come from the system, never from the librarian
        now = now_local(settings.timezone)
        loan = Loan(
            first_name=data.first_name, last_name=data.last_name, phone=data.phone, email=email,
            book_id=book.id, borrowed_at=now, due_date=now.date() + timedelta(days=settings.loan_days),
            issued_by=user.id,
        )
        db.add(loan)
        db.commit()
        db.refresh(loan)
    return to_out(loan, today_local(settings.timezone))


@router.get("", response_model=LoanListOut)
def list_loans(
    status: str = Query("all", pattern="^(all|active|returned|overdue)$"),
    q: str = "",
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(staff_user),
):
    today = today_local(settings.timezone)
    conditions = []
    if status == "active":
        conditions.append(Loan.returned_at.is_(None))
    elif status == "returned":
        conditions.append(Loan.returned_at.is_not(None))
    elif status == "overdue":
        conditions.append(and_(Loan.returned_at.is_(None), Loan.due_date < today))
    q = q.strip()
    if q:
        like = f"%{q}%"
        conditions.append(or_(
            Loan.first_name.ilike(like), Loan.last_name.ilike(like),
            (Loan.first_name + " " + Loan.last_name).ilike(like),
            Loan.phone.ilike(like), Loan.email.ilike(like),
            Loan.book_id.in_(select(Book.id).where(Book.title.ilike(like))),
        ))

    total = db.scalar(select(func.count(Loan.id)).where(*conditions)) or 0
    loans = db.scalars(
        select(Loan).where(*conditions)
        .order_by(Loan.returned_at.is_(None).desc(), Loan.due_date.asc(), Loan.id.desc())
        .limit(limit).offset(offset)
    ).unique().all()
    return LoanListOut(total=total, items=[to_out(loan, today) for loan in loans])


def _get_open_loan(db: Session, loan_id: int) -> Loan:
    loan = db.get(Loan, loan_id)
    if loan is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    if loan.returned_at is not None:
        raise HTTPException(status_code=409, detail="This book was already marked as returned.")
    return loan


@router.post("/{loan_id}/return", response_model=LoanOut)
def mark_returned(loan_id: int, db: Session = Depends(get_db), _: User = Depends(staff_user)):
    loan = _get_open_loan(db, loan_id)
    loan.returned_at = now_local(settings.timezone)
    db.commit()
    return to_out(loan, today_local(settings.timezone))


@router.post("/{loan_id}/renew", response_model=LoanOut)
def renew(loan_id: int, db: Session = Depends(get_db), _: User = Depends(staff_user)):
    loan = _get_open_loan(db, loan_id)
    if loan.renewals >= settings.max_renewals:
        raise HTTPException(status_code=409, detail=f"This book was already renewed {settings.max_renewals} times and cannot be renewed again.")
    today = today_local(settings.timezone)
    loan.due_date = max(loan.due_date, today) + timedelta(days=settings.renew_days)
    loan.renewals += 1
    loan.reminder_sent_at = None      # they get a fresh reminder before the new date
    loan.reminder_channels = None
    db.commit()
    return to_out(loan, today)
