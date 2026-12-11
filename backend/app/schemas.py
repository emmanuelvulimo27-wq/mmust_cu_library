import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .utils import normalize_phone

_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z '\-.]{1,39}$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,30}$")


def _check_password_bytes(v: str) -> str:
    if len(v.encode("utf-8")) > 72:
        raise ValueError("Password is too long (maximum 72 characters).")
    return v


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    username: str
    role: str
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LibrarianIn(BaseModel):
    full_name: str = Field(min_length=3, max_length=120)
    username: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return _check_password_bytes(v)

    @field_validator("full_name")
    @classmethod
    def _full_name(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("username")
    @classmethod
    def _username(cls, v: str) -> str:
        v = v.strip().lower()
        if not _USERNAME_RE.match(v):
            raise ValueError("Username must be 3 to 30 letters, numbers, dots, dashes or underscores.")
        return v


class PasswordIn(BaseModel):
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return _check_password_bytes(v)


class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(default="", max_length=150)
    category: str = Field(default="", max_length=80)
    copies: int = Field(default=1, ge=1, le=10000)

    @field_validator("title", "author", "category")
    @classmethod
    def _tidy(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, v: str) -> str:
        if not v:
            raise ValueError("Enter the book title.")
        return v


class BookOut(BaseModel):
    id: int
    title: str
    author: str
    category: str
    total_copies: int
    borrowed_copies: int
    available_copies: int


class BorrowIn(BaseModel):
    first_name: str
    last_name: str
    phone: str
    email: EmailStr
    book_id: int

    @field_validator("first_name", "last_name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not _NAME_RE.match(v):
            raise ValueError("Enter a valid name (letters only, at least 2 characters).")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        normalized = normalize_phone(v)
        if not normalized:
            raise ValueError("Enter a valid Kenyan phone number, for example 0712345678.")
        return normalized


class LoanOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    borrower_name: str
    phone: str
    email: str
    book_id: int
    book_title: str
    borrowed_at: datetime
    due_date: date
    returned_at: datetime | None
    days_remaining: int | None      # None once the book is returned
    status: str                     # BORROWED, OVERDUE or RETURNED
    renewals: int
    can_renew: bool
    reminder_sent: bool


class LoanListOut(BaseModel):
    total: int
    items: list[LoanOut]


class StatsOut(BaseModel):
    titles: int
    total_copies: int
    total_borrowed_ever: int
    currently_borrowed: int
    remaining_in_library: int
    returned: int
    overdue: int
    due_soon: int