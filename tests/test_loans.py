"""Testy wypozyczen, rezerwacji i zwrotow."""
from datetime import date, timedelta

from app import db
from app.models import (
    LOAN_ACTIVE,
    LOAN_RETURNED,
    RES_ACTIVE,
    RES_CANCELLED,
    RES_FULFILLED,
    Loan,
    Reservation,
)
from tests.conftest import login

# ---------- Logika domenowa modelu ----------

def test_loan_is_overdue_after_due_date():
    loan = Loan(
        user_id=1, book_id=1,
        loan_date=date.today() - timedelta(days=40),
        due_date=date.today() - timedelta(days=10),
        status=LOAN_ACTIVE,
    )
    assert loan.is_overdue() is True


def test_loan_not_overdue_when_returned():
    loan = Loan(
        user_id=1, book_id=1,
        loan_date=date.today() - timedelta(days=40),
        due_date=date.today() - timedelta(days=10),
        return_date=date.today() - timedelta(days=5),
        status=LOAN_RETURNED,
    )
    assert loan.is_overdue() is False


# ---------- Rezerwacje ----------

def test_reader_can_reserve_unavailable_book(
    client, reader_user, unavailable_book,
):
    login(client, "reader1", "password1234")
    resp = client.post(
        f"/books/{unavailable_book.id}/reserve", follow_redirects=True,
    )
    assert resp.status_code == 200
    res = db.session.query(Reservation).filter_by(
        user_id=reader_user.id, book_id=unavailable_book.id,
    ).first()
    assert res is not None
    assert res.status == RES_ACTIVE


def test_reader_cannot_reserve_available_book(client, reader_user, book):
    login(client, "reader1", "password1234")
    client.post(f"/books/{book.id}/reserve", follow_redirects=True)
    res = db.session.query(Reservation).filter_by(
        user_id=reader_user.id, book_id=book.id,
    ).count()
    assert res == 0


def test_reader_cannot_double_reserve(client, reader_user, unavailable_book):
    login(client, "reader1", "password1234")
    client.post(f"/books/{unavailable_book.id}/reserve", follow_redirects=True)
    client.post(f"/books/{unavailable_book.id}/reserve", follow_redirects=True)
    res = db.session.query(Reservation).filter_by(
        user_id=reader_user.id, book_id=unavailable_book.id,
    ).count()
    assert res == 1


def test_reader_can_cancel_own_reservation(
    client, reader_user, unavailable_book,
):
    login(client, "reader1", "password1234")
    client.post(f"/books/{unavailable_book.id}/reserve", follow_redirects=True)
    res = db.session.query(Reservation).first()
    client.post(f"/me/reservations/{res.id}/cancel", follow_redirects=True)
    db.session.refresh(res)
    assert res.status == RES_CANCELLED


# ---------- Wypozyczenia (panel admina) ----------

def test_admin_can_register_loan_and_decrements_copies(
    client, admin_user, reader_user, book,
):
    login(client, "admin", "admin123")
    assert book.copies_available == 2
    resp = client.post("/admin/loans/new", data={
        "username": "reader1", "book_id": book.id,
    }, follow_redirects=True)
    assert resp.status_code == 200
    db.session.refresh(book)
    assert book.copies_available == 1
    assert db.session.query(Loan).filter_by(
        user_id=reader_user.id, book_id=book.id,
    ).count() == 1


def test_loan_blocked_when_no_copies(
    client, admin_user, reader_user, unavailable_book,
):
    login(client, "admin", "admin123")
    client.post("/admin/loans/new", data={
        "username": "reader1", "book_id": unavailable_book.id,
    }, follow_redirects=True)
    assert db.session.query(Loan).count() == 0


def test_loan_fulfills_existing_reservation(
    client, admin_user, reader_user, unavailable_book,
):
    # Czytelnik rezerwuje
    login(client, "reader1", "password1234")
    client.post(
        f"/books/{unavailable_book.id}/reserve", follow_redirects=True,
    )
    # Simulate a return: put a copy back so the admin can check it out.
    unavailable_book.copies_available = 1
    db.session.commit()
    # Admin rejestruje wypozyczenie tej samej ksiazki temu samemu czytelnikowi.
    client.get("/auth/logout")
    login(client, "admin", "admin123")
    client.post("/admin/loans/new", data={
        "username": "reader1", "book_id": unavailable_book.id,
    }, follow_redirects=True)

    res = db.session.query(Reservation).first()
    assert res.status == RES_FULFILLED


def test_return_loan_increments_copies(
    client, admin_user, reader_user, book, active_loan,
):
    login(client, "admin", "admin123")
    db.session.refresh(book)
    before = book.copies_available  # 1 (po wypozyczeniu)
    client.post(f"/admin/loans/{active_loan.id}/return", follow_redirects=True)
    db.session.refresh(book)
    db.session.refresh(active_loan)
    assert book.copies_available == before + 1
    assert active_loan.status == LOAN_RETURNED
    assert active_loan.return_date == date.today()
