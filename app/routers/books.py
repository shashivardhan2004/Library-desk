from fastapi import APIRouter, Depends, HTTPException, Query, status

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.deps import get_db, require_librarian
from app.models import Book, Loan, User
from app.schemas import BookCreate, BookOut, BookUpdate

router = APIRouter(prefix="/books", tags=["books"])

def get_book_or_404(db: Session, book_id: int) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book

@router.get("", response_model=list[BookOut])
def list_books(
    q: str | None = None,
    author: str | None = None,
    available: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    stmt = select(Book).order_by(Book.title)
    if q:
        stmt = stmt.where(Book.title.ilike(f"%{q}%"))
    if author:
        stmt = stmt.where(Book.author.ilike(f"%{author}%"))
    if available:
        stmt = stmt.where(Book.copies_available > 0)
    return db.scalars(stmt.offset(skip).limit(limit)).all()

@router.get("/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    return get_book_or_404(db, book_id)

@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(
    data: BookCreate,
    db: Session = Depends(get_db),
    librarian: User = Depends(require_librarian),
):
    if db.scalar(select(Book).where(Book.isbn == data.isbn)):
        raise HTTPException(status_code=409, detail="ISBN already exists")
    book = Book(**data.model_dump(), copies_available=data.copies_total)
    db.add(book)
    db.commit()
    db.refresh(book)
    return book

@router.patch("/{book_id}", response_model=BookOut)
def update_book(
    book_id: int,
    data: BookUpdate,
    db: Session = Depends(get_db),
    librarian: User = Depends(require_librarian),
):
    book = get_book_or_404(db, book_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return book

@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
    librarian: User = Depends(require_librarian),
):
    book = get_book_or_404(db, book_id)
    loan_count = db.scalar(select(func.count()).select_from(Loan).where(Loan.book_id == book_id))
    if loan_count:
        raise HTTPException(status_code=409, detail="Book has loan history and cannot be deleted")
    db.delete(book)
    db.commit()