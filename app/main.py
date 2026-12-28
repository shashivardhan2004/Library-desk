import logging
from fastapi import FastAPI
from app.routers import auth, books, loans
logging.basicConfig(level=logging.INFO)
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="LibraryDesk", version="1.0.0")


app.include_router(auth.router)
app.include_router(books.router)
app.include_router(loans.router)


@app.get("/health")
def health():
    return {"status": "ok"}