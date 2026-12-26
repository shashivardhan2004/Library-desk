import logging
from datetime import date, timedelta
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Book, Loan, User


logger = logging.getLogger("librarydesk")


def calculate_fine(due_on: date, returned_on: date) -> int:
    """Rupees owed: fine_per_day for every day after the due date."""
    late_days = (returned_on - due_on).days
    return max(late_days, 0) * settings.fine_per_day

def borrow_book(db: Session, user: User, book_id: int) -> Loan:
    # with_for_update locks this book row until commit, so two people
    # cannot grab the last copy together (Postgres; SQLite ignores it)
    book = db.scalar(select(Book).where(Book.id == book_id).with_for_update())
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.copies_available < 1:
        raise HTTPException(status_code=409, detail="No copies available")
    active = db.scalars(
        select(Loan).where(Loan.user_id == user.id, Loan.returned_on.is_(None))
    ).all()
    if len(active) >= settings.max_active_loans:
        raise HTTPException(
            status_code=400,
            detail=f"Borrow limit reached ({settings.max_active_loans} books)",
        )
    if any(loan.book_id == book_id for loan in active):
        raise HTTPException(status_code=409, detail="You already have this book")
    today = date.today()
    loan = Loan(
        user_id=user.id,
        book_id=book.id,
        borrowed_on=today,
        due_on=today + timedelta(days=settings.loan_days),
    )
    book.copies_available -= 1
    db.add(loan)
    db.commit()  # loan row and copies_available change together
    db.refresh(loan)
    logger.info("user %s borrowed book %s", user.id, book.id)
    return loan

def return_book(db: Session, user: User, loan_id: int) -> Loan:
    loan = db.get(Loan, loan_id)
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.user_id != user.id and user.role != "librarian":
        raise HTTPException(status_code=403, detail="This is not your loan")
    if loan.returned_on is not None:
        raise HTTPException(status_code=409, detail="Already returned")
    book = db.scalar(select(Book).where(Book.id == loan.book_id).with_for_update())
    today = date.today()
    loan.returned_on = today
    loan.fine = calculate_fine(loan.due_on, today)
    book.copies_available += 1
    db.commit()
    db.refresh(loan)
    logger.info("loan %s returned, fine %s", loan.id, loan.fine)
    return loan