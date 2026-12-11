import csv
import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Book, Loan, User
from ..schemas import BookIn, BookOut
from ..security import admin_user, staff_user

router = APIRouter(prefix="/api/books", tags=["books"])

MAX_IMPORT_BYTES = 2_000_000
MAX_IMPORT_ROWS = 5000


def _borrowed_subquery():
    return (
        select(Loan.book_id.label("book_id"), func.count(Loan.id).label("n"))
        .where(Loan.returned_at.is_(None))
        .group_by(Loan.book_id)
        .subquery()
    )


def _to_out(book: Book, borrowed: int) -> BookOut:
    return BookOut(
        id=book.id, title=book.title, author=book.author, category=book.category,
        total_copies=book.total_copies, borrowed_copies=borrowed,
        available_copies=max(book.total_copies - borrowed, 0),
    )


def _borrowed_count(db: Session, book_id: int) -> int:
    return db.scalar(select(func.count(Loan.id)).where(Loan.book_id == book_id, Loan.returned_at.is_(None))) or 0


@router.get("", response_model=list[BookOut])
def list_books(q: str = "", available_only: bool = False, db: Session = Depends(get_db), _: User = Depends(staff_user)):
    borrowed = _borrowed_subquery()
    count = func.coalesce(borrowed.c.n, 0)
    stmt = select(Book, count).outerjoin(borrowed, borrowed.c.book_id == Book.id)
    q = q.strip()
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Book.title.ilike(like), Book.author.ilike(like), Book.category.ilike(like)))
    if available_only:
        stmt = stmt.where(Book.total_copies - count > 0)
    rows = db.execute(stmt.order_by(func.lower(Book.title))).all()
    return [_to_out(book, n) for book, n in rows]


def _find_same(db: Session, title: str, author: str) -> Book | None:
    return db.scalar(select(Book).where(func.lower(Book.title) == title.lower(), func.lower(Book.author) == author.lower()))


@router.post("", response_model=BookOut, status_code=201)
def add_book(data: BookIn, db: Session = Depends(get_db), _: User = Depends(staff_user)):
    if _find_same(db, data.title, data.author):
        raise HTTPException(status_code=409, detail="This book is already in the library. Edit it to change the number of copies.")
    book = Book(title=data.title, author=data.author, category=data.category, total_copies=data.copies)
    db.add(book)
    db.commit()
    return _to_out(book, 0)


@router.put("/{book_id}", response_model=BookOut)
def edit_book(book_id: int, data: BookIn, db: Session = Depends(get_db), _: User = Depends(staff_user)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found.")
    same = _find_same(db, data.title, data.author)
    if same is not None and same.id != book.id:
        raise HTTPException(status_code=409, detail="Another book with this title and author already exists.")
    borrowed = _borrowed_count(db, book.id)
    if data.copies < borrowed:
        raise HTTPException(status_code=409, detail=f"{borrowed} cop{'y is' if borrowed == 1 else 'ies are'} currently borrowed, so there cannot be fewer than {borrowed}.")
    book.title, book.author, book.category, book.total_copies = data.title, data.author, data.category, data.copies
    db.commit()
    return _to_out(book, borrowed)


@router.delete("/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found.")
    if db.scalar(select(func.count(Loan.id)).where(Loan.book_id == book_id)):
        raise HTTPException(status_code=409, detail="This book has borrowing records, so it cannot be deleted. Reduce its copies instead.")
    db.delete(book)
    db.commit()
    return {"deleted": True}


_ALIASES = {
    "title": {"title", "book", "book title", "name", "book name"},
    "author": {"author", "authors", "writer"},
    "category": {"category", "subject", "type", "section"},
    "copies": {"copies", "number of copies", "no. of copies", "quantity", "qty", "count"},
}


def _column_map(fieldnames: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for original in fieldnames:
        key = (original or "").strip().lower()
        for target, names in _ALIASES.items():
            if key in names and target not in mapping:
                mapping[target] = original
    return mapping


@router.post("/import")
def import_books(file: UploadFile = File(...), db: Session = Depends(get_db), _: User = Depends(staff_user)):
    """Upload a CSV file (save your Excel sheet as CSV). Columns: title, author, category, copies."""
    raw = file.file.read(MAX_IMPORT_BYTES + 1)
    if len(raw) > MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="File is too large (maximum 2 MB).")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
    columns = _column_map(reader.fieldnames or [])
    if "title" not in columns:
        raise HTTPException(status_code=400, detail="The first row must have a column called title (optional: author, category, copies).")

    existing = {(b.title.lower(), b.author.lower()): b for b in db.scalars(select(Book)).all()}
    created = updated = 0
    errors: list[str] = []
    for line, row in enumerate(reader, start=2):
        if line - 1 > MAX_IMPORT_ROWS:
            errors.append(f"Stopped after {MAX_IMPORT_ROWS} rows.")
            break
        if not any((v or "").strip() for v in row.values() if isinstance(v, str)):
            continue
        try:
            copies_text = (row.get(columns.get("copies", ""), "") or "").strip()
            item = BookIn(
                title=row.get(columns["title"], "") or "",
                author=row.get(columns.get("author", ""), "") or "",
                category=row.get(columns.get("category", ""), "") or "",
                copies=int(copies_text) if copies_text else 1,
            )
        except (ValidationError, ValueError):
            errors.append(f"Row {line}: could not read this book (check the title and that copies is a whole number from 1).")
            continue
        found = existing.get((item.title.lower(), item.author.lower()))
        if found:
            found.total_copies += item.copies
            updated += 1
        else:
            book = Book(title=item.title, author=item.author, category=item.category, total_copies=item.copies)
            db.add(book)
            existing[(item.title.lower(), item.author.lower())] = book
            created += 1
    db.commit()
    return {"created": created, "updated": updated, "errors": errors[:30], "error_count": len(errors)}
