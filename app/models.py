import hashlib
from datetime import UTC, date, datetime, timedelta

from flask import session
from flask_login import UserMixin
from sqlalchemy import CheckConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app import db

ROLE_READER = "reader"
ROLE_ADMIN = "admin"

LOAN_ACTIVE = "active"
LOAN_RETURNED = "returned"
LOAN_OVERDUE = "overdue"

RES_ACTIVE = "active"
RES_FULFILLED = "fulfilled"
RES_CANCELLED = "cancelled"

def _utcnow() -> datetime:
    return datetime.now(UTC)


def _current_lang() -> str:
    try:
        lang = session.get("lang", "en")
    except RuntimeError:
        lang = "en"
    return lang if lang in ("en", "pl", "de", "uk") else "en"

class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default=ROLE_READER)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    loans = db.relationship("Loan", back_populates="user", lazy="dynamic")
    reservations = db.relationship(
        "Reservation", back_populates="user",
        lazy="dynamic", cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("role IN ('reader','admin')", name="ck_users_role"),
    )

    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def __repr__(self) -> str:
        return f"<User {self.username}>"

class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    name_pl = db.Column(db.String(80), nullable=True)
    name_de = db.Column(db.String(80), nullable=True)
    name_uk = db.Column(db.String(80), nullable=True)

    books = db.relationship("Book", back_populates="category")

    @property
    def localized_name(self) -> str:
        lang = _current_lang()
        if lang == "pl" and self.name_pl:
            return self.name_pl
        if lang == "de" and self.name_de:
            return self.name_de
        if lang == "uk" and self.name_uk:
            return self.name_uk
        return self.name

    def __repr__(self) -> str:
        return f"<Category {self.name}>"

class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    title_pl = db.Column(db.String(200), nullable=True)
    title_de = db.Column(db.String(200), nullable=True)
    title_uk = db.Column(db.String(200), nullable=True)
    author = db.Column(db.String(120), nullable=False, index=True)
    isbn = db.Column(db.String(20), unique=True, nullable=True)
    year = db.Column(db.Integer, nullable=True)
    description = db.Column(db.Text, nullable=True)
    description_pl = db.Column(db.Text, nullable=True)
    description_de = db.Column(db.Text, nullable=True)
    description_uk = db.Column(db.Text, nullable=True)
    cover_url = db.Column(db.String(300), nullable=True)
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    copies_total = db.Column(db.Integer, nullable=False, default=1)
    copies_available = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    category = db.relationship("Category", back_populates="books")
    loans = db.relationship("Loan", back_populates="book", lazy="dynamic")
    reservations = db.relationship(
        "Reservation", back_populates="book",
        lazy="dynamic", cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("copies_total >= 0", name="ck_books_total"),
        CheckConstraint(
            "copies_available >= 0 AND copies_available <= copies_total",
            name="ck_books_avail",
        ),
        CheckConstraint(
            "year IS NULL OR (year BETWEEN 1450 AND 2100)",
            name="ck_books_year",
        ),
    )

    @property
    def is_available(self) -> bool:
        return self.copies_available > 0

    @property
    def localized_title(self) -> str:
        lang = _current_lang()
        if lang == "pl" and self.title_pl:
            return self.title_pl
        if lang == "de" and self.title_de:
            return self.title_de
        if lang == "uk" and self.title_uk:
            return self.title_uk
        return self.title

    @property
    def localized_description(self) -> str | None:
        lang = _current_lang()
        if lang == "pl" and self.description_pl:
            return self.description_pl
        if lang == "de" and self.description_de:
            return self.description_de
        if lang == "uk" and self.description_uk:
            return self.description_uk
        return self.description

    @property
    def cover_image(self) -> str:
        if self.cover_url:
            return self.cover_url
        if self.isbn:
            clean_isbn = self.isbn.replace("-", "").replace(" ", "")
            return f"https://covers.openlibrary.org/b/isbn/{clean_isbn}-M.jpg"
        return ""

    @property
    def cover_hue(self) -> int:
        """Stable colour for the generated cover, derived from ISBN or title."""
        key = (self.isbn or self.title or "").encode()
        return int(hashlib.sha1(key).hexdigest()[:4], 16) % 360

    def __repr__(self) -> str:
        return f"<Book {self.title}>"

class Loan(db.Model):
    __tablename__ = "loans"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    book_id = db.Column(
        db.Integer, db.ForeignKey("books.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    loan_date = db.Column(db.Date, nullable=False, default=date.today)
    due_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(10), nullable=False, default=LOAN_ACTIVE)

    user = db.relationship("User", back_populates="loans")
    book = db.relationship("Book", back_populates="loans")

    __table_args__ = (
        CheckConstraint(
            "status IN ('active','returned','overdue')",
            name="ck_loans_status",
        ),
    )

    def is_overdue(self, today: date | None = None) -> bool:
        today = today or date.today()
        return self.return_date is None and self.due_date < today

    @staticmethod
    def default_due_date(period_days: int) -> date:
        return date.today() + timedelta(days=period_days)

class Reservation(db.Model):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    book_id = db.Column(
        db.Integer, db.ForeignKey("books.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    reservation_date = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(10), nullable=False, default=RES_ACTIVE)

    user = db.relationship("User", back_populates="reservations")
    book = db.relationship("Book", back_populates="reservations")

    __table_args__ = (
        CheckConstraint(
            "status IN ('active','fulfilled','cancelled')",
            name="ck_res_status",
        ),
    )
