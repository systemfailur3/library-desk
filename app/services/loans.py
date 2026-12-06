"""Loan, return and reservation rules in one place.

Routes only translate HTTP <-> these functions, so the HTML views, the admin
desk and anything added later (API, CLI) cannot drift apart.
"""
from __future__ import annotations

from datetime import date

from sqlalchemy import case, update

from app import db
from app.models import (
    LOAN_ACTIVE,
    LOAN_OVERDUE,
    LOAN_RETURNED,
    RES_ACTIVE,
    RES_CANCELLED,
    RES_FULFILLED,
    Book,
    Loan,
    Reservation,
    User,
)

MAX_ACTIVE_LOANS_PER_USER = 5
OPEN_LOAN_STATES = (LOAN_ACTIVE, LOAN_OVERDUE)


class LibraryError(Exception):
    """Business rule violation. `flash_key` is an i18n key for the UI."""

    flash_key = "flash.error"
    category = "warning"

    def __init__(self, **params):
        super().__init__(self.flash_key)
        self.params = params


class AllCopiesBorrowed(LibraryError):
    flash_key = "flash.all_borrowed"


class AlreadyLoaned(LibraryError):
    flash_key = "flash.already_loaned"


class LoanLimitReached(LibraryError):
    flash_key = "flash.loan_limit_reached"
    category = "danger"


class BookAvailable(LibraryError):
    flash_key = "flash.book_available_pickup"
    category = "info"


class AlreadyReserved(LibraryError):
    flash_key = "flash.already_reserved"


class ReservationNotActive(LibraryError):
    flash_key = "flash.reservation_cant_cancel"


class AlreadyReturned(LibraryError):
    flash_key = "flash.already_returned"


def _queue(book: Book) -> list[int]:
    """User ids with an active reservation, oldest first."""
    rows = (
        db.session.query(Reservation.user_id)
        .filter_by(book_id=book.id, status=RES_ACTIVE)
        .order_by(Reservation.reservation_date, Reservation.id)
        .all()
    )
    return [uid for (uid,) in rows]


def can_walk_in(book: Book) -> bool:
    """True if a reader with no reservation could take a copy right now.

    Copies that are free but already promised to people waiting in the
    queue do not count.
    """
    return book.copies_available - len(_queue(book)) > 0


def checkout(user: User, book: Book, period_days: int) -> Loan:
    """Lend one copy of `book` to `user`.

    Fairness: with a waiting list, free copies go to the first people in the
    queue. Everyone else has to wait, even if a copy is physically on the shelf.
    """
    already = (
        db.session.query(Loan)
        .filter(Loan.user_id == user.id, Loan.book_id == book.id,
                Loan.status.in_(OPEN_LOAN_STATES))
        .first()
    )
    if already:
        raise AlreadyLoaned()

    open_loans = (
        db.session.query(Loan)
        .filter(Loan.user_id == user.id, Loan.status.in_(OPEN_LOAN_STATES))
        .count()
    )
    if open_loans >= MAX_ACTIVE_LOANS_PER_USER:
        raise LoanLimitReached(limit=MAX_ACTIVE_LOANS_PER_USER)

    queue = _queue(book)
    first_in_line = user.id in queue[: max(book.copies_available, 0)]
    if not first_in_line and book.copies_available - len(queue) <= 0:
        raise AllCopiesBorrowed()

    # Atomic decrement: two simultaneous requests for the last copy cannot
    # both succeed, the loser updates zero rows.
    taken = db.session.execute(
        update(Book)
        .where(Book.id == book.id, Book.copies_available > 0)
        .values(copies_available=Book.copies_available - 1)
    ).rowcount
    if not taken:
        db.session.rollback()
        raise AllCopiesBorrowed()

    loan = Loan(user_id=user.id, book_id=book.id,
                due_date=Loan.default_due_date(period_days))
    db.session.add(loan)

    reservation = (
        db.session.query(Reservation)
        .filter_by(user_id=user.id, book_id=book.id, status=RES_ACTIVE)
        .first()
    )
    if reservation:
        reservation.status = RES_FULFILLED

    db.session.commit()
    db.session.refresh(book)
    return loan


def return_loan(loan: Loan) -> Loan:
    if loan.status == LOAN_RETURNED:
        raise AlreadyReturned()
    loan.return_date = date.today()
    loan.status = LOAN_RETURNED
    db.session.execute(
        update(Book)
        .where(Book.id == loan.book_id)
        .values(copies_available=case(
            (Book.copies_available < Book.copies_total, Book.copies_available + 1),
            else_=Book.copies_available,
        ))
    )
    db.session.commit()
    db.session.refresh(loan.book)
    return loan


def reserve(user: User, book: Book) -> Reservation:
    if can_walk_in(book):
        raise BookAvailable()
    existing = (
        db.session.query(Reservation)
        .filter_by(user_id=user.id, book_id=book.id, status=RES_ACTIVE)
        .first()
    )
    if existing:
        raise AlreadyReserved()
    reservation = Reservation(user_id=user.id, book_id=book.id)
    db.session.add(reservation)
    db.session.commit()
    return reservation


def cancel_reservation(reservation: Reservation) -> None:
    if reservation.status != RES_ACTIVE:
        raise ReservationNotActive()
    reservation.status = RES_CANCELLED
    db.session.commit()


def mark_overdue(today: date | None = None) -> int:
    """Flip active loans past their due date to 'overdue'. Returns the count."""
    today = today or date.today()
    result = db.session.execute(
        update(Loan)
        .where(Loan.status == LOAN_ACTIVE, Loan.due_date < today)
        .values(status=LOAN_OVERDUE)
    )
    db.session.commit()
    return result.rowcount
