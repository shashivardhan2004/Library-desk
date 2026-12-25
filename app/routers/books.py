from fastapi import APIRouter, Depends, HTTPException, Query

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.deps import get_db
from app.models import Book
from app.schemas import BookOut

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