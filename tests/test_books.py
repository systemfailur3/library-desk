"""Testy katalogu ksiazek i panelu admina (CRUD)."""
from app import db
from app.models import Book
from tests.conftest import login


def test_catalog_lists_book(client, book):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"The Doll" in resp.data


def test_catalog_search_by_title(client, book):
    resp = client.get("/?q=doll")
    assert b"The Doll" in resp.data


def test_catalog_search_by_author(client, book):
    resp = client.get("/?q=Prus")
    assert b"The Doll" in resp.data


def test_catalog_search_no_results(client, book):
    resp = client.get("/?q=xyznothing")
    assert b"The Doll" not in resp.data
    assert b"No books match your criteria" in resp.data


def test_book_detail_ok(client, book):
    resp = client.get(f"/books/{book.id}")
    assert resp.status_code == 200
    assert b"The Doll" in resp.data
    assert b"Prus" in resp.data


def test_book_detail_404(client):
    resp = client.get("/books/9999")
    assert resp.status_code == 404


def test_admin_can_add_book(client, admin_user, category):
    login(client, "admin", "admin123")
    resp = client.post("/admin/books/new", data={
        "title": "Pan Tadeusz", "author": "Adam Mickiewicz",
        "isbn": "978-83-04-04999-2", "year": 1834,
        "category_id": category.id, "copies_total": 3,
    }, follow_redirects=True)
    assert resp.status_code == 200
    b = db.session.query(Book).filter_by(title="Pan Tadeusz").first()
    assert b is not None
    assert b.copies_total == 3
    assert b.copies_available == 3


def test_admin_can_edit_book(client, admin_user, book):
    login(client, "admin", "admin123")
    resp = client.post(f"/admin/books/{book.id}/edit", data={
        "title": "The Doll (new edition)", "author": book.author,
        "isbn": book.isbn, "year": book.year,
        "category_id": book.category_id, "copies_total": 5,
    }, follow_redirects=True)
    assert resp.status_code == 200
    db.session.refresh(book)
    assert book.title == "The Doll (new edition)"
    assert book.copies_total == 5


def test_admin_can_delete_book_without_loans(client, admin_user, book):
    login(client, "admin", "admin123")
    resp = client.post(f"/admin/books/{book.id}/delete", follow_redirects=True)
    assert resp.status_code == 200
    assert db.session.get(Book, book.id) is None


def test_admin_cannot_delete_book_with_active_loan(
    client, admin_user, book, active_loan,
):
    login(client, "admin", "admin123")
    resp = client.post(f"/admin/books/{book.id}/delete", follow_redirects=True)
    assert resp.status_code == 200
    # The book still exists - deletion is blocked.
    assert db.session.get(Book, book.id) is not None


def test_reader_cannot_add_book(client, reader_user):
    login(client, "reader1", "password1234")
    resp = client.post("/admin/books/new", data={
        "title": "X", "author": "Y", "copies_total": 1,
    })
    assert resp.status_code == 403
