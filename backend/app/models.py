from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base
from .utils import now_local


def _now() -> datetime:
    from .config import settings
    return now_local(settings.timezone)


class User(Base):
    """Staff accounts: role is ADMIN or LIBRARIAN."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(12), default="LIBRARIAN")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    author: Mapped[str] = mapped_column(String(150), default="")
    category: Mapped[str] = mapped_column(String(80), default="")
    total_copies: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    loans: Mapped[list["Loan"]] = relationship(back_populates="book")


class Loan(Base):
    """One person borrowing one book. returned_at stays empty until the book is brought back."""
    __tablename__ = "loans"
    __table_args__ = (Index("ix_loans_open", "returned_at", "due_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(40))
    last_name: Mapped[str] = mapped_column(String(40))
    phone: Mapped[str] = mapped_column(String(16), index=True)      # always +2547XXXXXXXX
    email: Mapped[str] = mapped_column(String(254), index=True)     # always lower case
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), index=True)
    borrowed_at: Mapped[datetime] = mapped_column(DateTime, default=_now)   # set by the system
    due_date: Mapped[date] = mapped_column(Date)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    renewals: Mapped[int] = mapped_column(Integer, default=0)
    reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reminder_channels: Mapped[str | None] = mapped_column(String(40), nullable=True)
    issued_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    book: Mapped[Book] = relationship(back_populates="loans", lazy="joined")
