"""Shared pytest fixtures."""
from datetime import date, timedelta

import pytest

from app import create_app, db
from app.models import (
    LOAN_ACTIVE,
    ROLE_ADMIN,
    ROLE_READER,
    Book,
    Category,
    Loan,
    User,
)


@pytest.fixture
def app():
    app = create_app("config.TestConfig")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_user(app):
    u = User(username="admin", email="admin@x.local", role=ROLE_ADMIN)
    u.set_password("admin123")
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture
def reader_user(app):
    u = User(username="reader1", email="r1@x.local", role=ROLE_READER)
    u.set_password("password1234")
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture
def category(app):
    c = Category(name="Classic novel")
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture
def book(app, category):
    b = Book(
        title="The Doll", author="Boleslaw Prus",
        isbn="978-83-04-04999-1", year=1890,
        category_id=category.id, copies_total=2, copies_available=2,
    )
    db.session.add(b)
    db.session.commit()
    return b


@pytest.fixture
def unavailable_book(app, category):
    b = Book(
        title="Solaris", author="Stanislaw Lem",
        isbn="978-83-08-04711-0", year=1961,
        category_id=category.id, copies_total=1, copies_available=0,
    )
    db.session.add(b)
    db.session.commit()
    return b


@pytest.fixture
def active_loan(app, reader_user, book):
    loan = Loan(
        user_id=reader_user.id, book_id=book.id,
        loan_date=date.today() - timedelta(days=5),
        due_date=date.today() + timedelta(days=25),
        status=LOAN_ACTIVE,
    )
    book.copies_available -= 1
    db.session.add(loan)
    db.session.commit()
    return loan


def login(client, username, password):
    return client.post(
        "/auth/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )
