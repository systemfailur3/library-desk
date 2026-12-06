from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app import db
from app.models import (
    LOAN_ACTIVE,
    LOAN_OVERDUE,
    LOAN_RETURNED,
    RES_ACTIVE,
    RES_FULFILLED,
    ROLE_READER,
    Book,
    Loan,
    Reservation,
    User,
)
from app.services import loans as svc


def make_reader(name):
    u = User(username=name, email=f"{name}@x.local", role=ROLE_READER)
    u.set_password("password1234")
    db.session.add(u)
    db.session.commit()
    return u


def test_free_copy_goes_to_first_in_queue(app, reader_user, unavailable_book):
    """A copy is on the shelf, but the reservation holder has priority."""
    waiting = reader_user
    walk_in = make_reader("walkin")
    svc.reserve(waiting, unavailable_book)

    unavailable_book.copies_available = 1  # somebody returned the book
    db.session.commit()

    with pytest.raises(svc.AllCopiesBorrowed):
        svc.checkout(walk_in, unavailable_book, 30)

    loan = svc.checkout(waiting, unavailable_book, 30)
    assert loan.user_id == waiting.id
    reservation = db.session.query(Reservation).filter_by(user_id=waiting.id).one()
    assert reservation.status == RES_FULFILLED


def test_walk_in_allowed_when_copies_exceed_queue(app, reader_user, book):
    # two copies, nobody waiting
    assert svc.can_walk_in(book)
    assert svc.checkout(reader_user, book, 30).status == LOAN_ACTIVE


def test_cannot_reserve_when_a_copy_is_free_for_everyone(app, reader_user, book):
    with pytest.raises(svc.BookAvailable):
        svc.reserve(reader_user, book)


def test_loan_limit(app, reader_user, category):
    for i in range(svc.MAX_ACTIVE_LOANS_PER_USER):
        b = Book(title=f"Book {i}", author="A", category_id=category.id,
                 copies_total=1, copies_available=1)
        db.session.add(b)
        db.session.commit()
        svc.checkout(reader_user, b, 30)

    extra = Book(title="One too many", author="A", category_id=category.id,
                 copies_total=1, copies_available=1)
    db.session.add(extra)
    db.session.commit()
    with pytest.raises(svc.LoanLimitReached) as err:
        svc.checkout(reader_user, extra, 30)
    assert err.value.params == {"limit": svc.MAX_ACTIVE_LOANS_PER_USER}


def test_stale_snapshot_cannot_oversell_last_copy(app, reader_user, unavailable_book):
    """Two requests read 'one copy left'; the DB guard lets only one win."""
    stale = SimpleNamespace(id=unavailable_book.id, copies_available=1)
    with pytest.raises(svc.AllCopiesBorrowed):
        svc.checkout(reader_user, stale, 30)
    db.session.refresh(unavailable_book)
    assert unavailable_book.copies_available == 0
    assert db.session.query(Loan).count() == 0


def test_return_restores_copy_but_never_exceeds_total(app, active_loan, book):
    assert book.copies_available == 1
    svc.return_loan(active_loan)
    assert book.copies_available == 2
    assert active_loan.status == LOAN_RETURNED

    with pytest.raises(svc.AlreadyReturned):
        svc.return_loan(active_loan)
    assert book.copies_available == 2


def test_mark_overdue_only_touches_late_active_loans(app, reader_user, book):
    late = Loan(user_id=reader_user.id, book_id=book.id,
                due_date=date.today() - timedelta(days=1), status=LOAN_ACTIVE)
    fine = Loan(user_id=reader_user.id, book_id=book.id,
                due_date=date.today() + timedelta(days=3), status=LOAN_ACTIVE)
    done = Loan(user_id=reader_user.id, book_id=book.id,
                due_date=date.today() - timedelta(days=9), status=LOAN_RETURNED,
                return_date=date.today() - timedelta(days=10))
    db.session.add_all([late, fine, done])
    db.session.commit()

    assert svc.mark_overdue() == 1
    assert svc.mark_overdue() == 0
    db.session.refresh(late), db.session.refresh(fine), db.session.refresh(done)
    assert (late.status, fine.status, done.status) == (LOAN_OVERDUE, LOAN_ACTIVE, LOAN_RETURNED)


def test_cancel_reservation_twice_fails(app, reader_user, unavailable_book):
    res = svc.reserve(reader_user, unavailable_book)
    assert res.status == RES_ACTIVE
    svc.cancel_reservation(res)
    with pytest.raises(svc.ReservationNotActive):
        svc.cancel_reservation(res)
