from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.deps import get_current_user, get_db, require_librarian
from app.models import Loan, User
from app.schemas import LoanOut
from app.services import loan_service

router = APIRouter(tags=["loans"])

@router.post("/books/{book_id}/borrow", response_model=LoanOut, status_code=status.HTTP_201_CREATED)
def borrow(
    book_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return loan_service.borrow_book(db, user, book_id)
@router.post("/loans/{loan_id}/return", response_model=LoanOut)
def return_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return loan_service.return_book(db, user, loan_id)

@router.get("/loans/me", response_model=list[LoanOut])
def my_loans(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(Loan)
        .where(Loan.user_id == user.id)
        .options(joinedload(Loan.book))
        .order_by(Loan.id.desc())
    )
    return db.scalars(stmt).all()

@router.get("/loans", response_model=list[LoanOut])
def all_loans(
    overdue: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    librarian: User = Depends(require_librarian),
):
    stmt = select(Loan).options(joinedload(Loan.book)).order_by(Loan.id.desc())
    if overdue:
        stmt = stmt.where(Loan.returned_on.is_(None), Loan.due_on < date.today())
    return db.scalars(stmt.offset(skip).limit(limit)).all()