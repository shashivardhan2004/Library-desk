from sqlalchemy import select
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Book, User
from app.security import hash_password

BOOKS = [
    ("Atomic Habits", "James Clear", "9781847941831", 3),
    ("The Pragmatic Programmer", "Andrew Hunt", "9780135957059", 2),
    ("Clean Code", "Robert C. Martin", "9780132350884", 2),
    ("Python Crash Course", "Eric Matthes", "9781718502703", 4),
    ("Deep Work", "Cal Newport", "9781455586691", 1),
    ("Think Like a Programmer", "V. Anton Spraul", "9781593274245", 2),
]
def run() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if not db.scalar(select(User).where(User.email == settings.librarian_email)):
            db.add(User(name="Head Librarian",
                        email=settings.librarian_email,
                        hashed_password=hash_password(settings.librarian_password),
                        role="librarian"))
        for title, author, isbn, copies in BOOKS:
            if not db.scalar(select(Book).where(Book.isbn == isbn)):
                db.add(Book(title=title, author=author, isbn=isbn,
                            copies_total=copies, copies_available=copies))
        db.commit()
    print("Seed done:", len(BOOKS), "books")

if __name__ == "__main__":  
    run()