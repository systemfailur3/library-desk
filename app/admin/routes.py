from datetime import date

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    url_for,
)
from sqlalchemy import func

from app import db
from app.decorators import admin_required
from app.forms import BookForm, CategoryForm, RegisterLoanForm
from app.i18n import t
from app.models import (
    LOAN_ACTIVE,
    LOAN_OVERDUE,
    ROLE_READER,
    Book,
    Category,
    Loan,
    User,
)
from app.services import loans as loan_service
from app.services.loans import LibraryError

admin_bp = Blueprint("admin", __name__, template_folder="../templates/admin")

@admin_bp.route("/")
@admin_required
def dashboard():
    today = date.today()

    db.session.query(Loan).filter(
        Loan.status == LOAN_ACTIVE, Loan.due_date < today,
    ).update({Loan.status: LOAN_OVERDUE}, synchronize_session=False)
    db.session.commit()

    stats = {
        "books_total": db.session.query(func.count(Book.id)).scalar(),
        "readers_total": db.session.query(func.count(User.id)).filter(User.role == ROLE_READER).scalar(),
        "active_loans": db.session.query(func.count(Loan.id)).filter(
            Loan.status.in_([LOAN_ACTIVE, LOAN_OVERDUE])
        ).scalar(),
        "overdue_loans": db.session.query(func.count(Loan.id)).filter(
            Loan.status == LOAN_OVERDUE
        ).scalar(),
    }

    top_rows = db.session.query(
        Book, func.count(Loan.id).label("borrows"),
    ).outerjoin(Loan, Loan.book_id == Book.id).group_by(
        Book.id
    ).order_by(func.count(Loan.id).desc()).limit(5).all()
    top = [{"book": b, "borrows": n} for b, n in top_rows]

    return render_template("admin/dashboard.html", stats=stats, top=top)

@admin_bp.route("/books")
@admin_required
def books():
    items = db.session.query(Book).order_by(Book.title).all()
    return render_template("admin/books.html", books=items)

def _populate_categories(form: BookForm) -> None:
    form.category_id.choices = [(0, t("option.no_category"))] + [
        (c.id, c.name) for c in db.session.query(Category).order_by(Category.name).all()
    ]

@admin_bp.route("/books/new", methods=["GET", "POST"])
@admin_required
def book_new():
    form = BookForm()
    _populate_categories(form)
    if form.validate_on_submit():
        book = Book(
            title=form.title.data.strip(),
            author=form.author.data.strip(),
            isbn=(form.isbn.data or "").strip() or None,
            year=form.year.data,
            category_id=form.category_id.data or None,
            copies_total=form.copies_total.data,
            copies_available=form.copies_total.data,
        )
        db.session.add(book)
        db.session.commit()
        flash(t("flash.book_added"), "success")
        return redirect(url_for("admin.books"))
    return render_template("admin/book_form.html", form=form, mode="new")

@admin_bp.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@admin_required
def book_edit(book_id):
    book = db.session.get(Book, book_id) or abort(404)
    form = BookForm(obj=book)
    _populate_categories(form)
    if form.validate_on_submit():
        new_total = form.copies_total.data
        diff = new_total - book.copies_total
        book.title = form.title.data.strip()
        book.author = form.author.data.strip()
        book.isbn = (form.isbn.data or "").strip() or None
        book.year = form.year.data
        book.category_id = form.category_id.data or None
        book.copies_total = new_total

        book.copies_available = max(0, min(book.copies_available + diff, new_total))
        db.session.commit()
        flash(t("flash.changes_saved"), "success")
        return redirect(url_for("admin.books"))
    return render_template("admin/book_form.html", form=form, mode="edit", book=book)

@admin_bp.route("/books/<int:book_id>/delete", methods=["POST"])
@admin_required
def book_delete(book_id):
    book = db.session.get(Book, book_id) or abort(404)
    active = db.session.query(Loan).filter(
        Loan.book_id == book.id,
        Loan.status.in_([LOAN_ACTIVE, LOAN_OVERDUE]),
    ).count()
    if active:
        flash(t("flash.cant_delete_active_loans", count=active), "danger")
        return redirect(url_for("admin.books"))
    db.session.delete(book)
    db.session.commit()
    flash(t("flash.book_deleted"), "info")
    return redirect(url_for("admin.books"))

@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        if db.session.query(Category).filter_by(name=name).first():
            flash(t("flash.category_exists"), "warning")
        else:
            db.session.add(Category(name=name))
            db.session.commit()
            flash(t("flash.category_added"), "success")
        return redirect(url_for("admin.categories"))
    items = db.session.query(Category).order_by(Category.name).all()
    return render_template("admin/categories.html", form=form, items=items)

@admin_bp.route("/users")
@admin_required
def users():
    items = db.session.query(User).order_by(User.username).all()
    return render_template("admin/users.html", users=items)

@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def user_delete(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if user.is_admin:
        flash(t("flash.cant_delete_admin"), "warning")
        return redirect(url_for("admin.users"))
    db.session.query(Loan).filter(Loan.user_id == user.id).delete(synchronize_session=False)
    name = user.username
    db.session.delete(user)
    db.session.commit()
    flash(t("flash.user_deleted", name=name), "info")
    return redirect(url_for("admin.users"))

@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def user_toggle(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if user.is_admin:
        flash(t("flash.cant_block_admin"), "warning")
    else:
        user.is_active = not user.is_active
        db.session.commit()
        state = t("state.active") if user.is_active else t("state.blocked")
        flash(t("flash.user_state", name=user.username, state=state), "info")
    return redirect(url_for("admin.users"))

@admin_bp.route("/loans")
@admin_required
def loans():
    items = db.session.query(Loan).filter(
        Loan.status.in_([LOAN_ACTIVE, LOAN_OVERDUE]),
    ).order_by(Loan.due_date).all()
    return render_template("admin/loans.html", loans=items)

@admin_bp.route("/loans/new", methods=["GET", "POST"])
@admin_required
def loan_new():
    form = RegisterLoanForm()
    if form.validate_on_submit():
        user = db.session.query(User).filter_by(username=form.username.data.strip()).first()
        book = db.session.get(Book, form.book_id.data)
        if user is None or not user.is_active:
            flash(t("flash.reader_not_found"), "danger")
        elif book is None:
            flash(t("flash.book_not_found"), "danger")
        else:
            try:
                loan = loan_service.checkout(
                    user, book, current_app.config["LOAN_PERIOD_DAYS"])
            except LibraryError as exc:
                flash(t(exc.flash_key, **exc.params), exc.category)
            else:
                flash(
                    t("flash.loan_registered", title=book.title,
                      user=user.username, due=loan.due_date.isoformat()),
                    "success",
                )
                return redirect(url_for("admin.loans"))
    return render_template("admin/register_loan.html", form=form)

@admin_bp.route("/loans/<int:loan_id>/return", methods=["POST"])
@admin_required
def loan_return(loan_id):
    loan = db.session.get(Loan, loan_id) or abort(404)
    try:
        loan_service.return_loan(loan)
    except LibraryError as exc:
        flash(t(exc.flash_key, **exc.params), exc.category)
        return redirect(url_for("admin.loans"))
    flash(t("flash.return_registered", title=loan.book.title), "success")
    return redirect(url_for("admin.loans"))
