
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from app import db
from app.i18n import t
from app.models import (
    LOAN_ACTIVE,
    LOAN_OVERDUE,
    LOAN_RETURNED,
    RES_ACTIVE,
    ROLE_READER,
    Book,
    Category,
    Loan,
    Reservation,
    User,
)
from app.services import loans as loan_service
from app.services.loans import LibraryError

main_bp = Blueprint("main", __name__, template_folder="../templates/main")

@main_bp.route("/")
def index():

    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category", type=int)
    page = request.args.get("page", default=1, type=int)
    per_page = current_app.config["BOOKS_PER_PAGE"]

    query = db.session.query(Book)

    if q:
        like = f"%{q}%"
        query = query.filter(or_(Book.title.ilike(like), Book.author.ilike(like)))

    if category_id:
        query = query.filter(Book.category_id == category_id)

    query = query.order_by(Book.title.asc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    categories = db.session.query(Category).order_by(Category.name).all()
    stats = {
        "books_count": db.session.query(func.count(Book.id)).scalar() or 0,
        "categories_count": db.session.query(func.count(Category.id)).scalar() or 0,
        "readers_count": db.session.query(func.count(User.id)).filter(User.role == ROLE_READER).scalar() or 0,
    }
    return render_template(
        "main/index.html",
        pagination=pagination,
        categories=categories,
        q=q,
        selected_category=category_id,
        stats=stats,
    )

@main_bp.route("/books/<int:book_id>")
def book_detail(book_id):
    book = db.session.get(Book, book_id) or abort(404)

    user_has_reservation = False
    if current_user.is_authenticated:
        user_has_reservation = db.session.query(Reservation).filter_by(
            user_id=current_user.id, book_id=book.id, status=RES_ACTIVE,
        ).first() is not None

    total_borrows = db.session.query(Loan).filter_by(book_id=book.id).count()

    return render_template(
        "main/book_detail.html",
        book=book,
        user_has_reservation=user_has_reservation,
        total_borrows=total_borrows,
        loan_period=current_app.config["LOAN_PERIOD_DAYS"],
    )

@main_bp.route("/books/<int:book_id>/loan", methods=["POST"])
@login_required
def loan_book(book_id):
    if current_user.is_admin:
        abort(403)
    book = db.session.get(Book, book_id) or abort(404)
    try:
        loan = loan_service.checkout(
            current_user, book, current_app.config["LOAN_PERIOD_DAYS"])
    except LibraryError as exc:
        flash(t(exc.flash_key, **exc.params), exc.category)
        return redirect(url_for("main.book_detail", book_id=book.id))
    flash(
        t("flash.loan_success", title=book.localized_title, due=loan.due_date.isoformat()),
        "success",
    )
    return redirect(url_for("main.my_loans"))

@main_bp.route("/books/<int:book_id>/reserve", methods=["POST"])
@login_required
def reserve_book(book_id):
    book = db.session.get(Book, book_id) or abort(404)
    try:
        loan_service.reserve(current_user, book)
    except LibraryError as exc:
        flash(t(exc.flash_key, **exc.params), exc.category)
        return redirect(url_for("main.book_detail", book_id=book.id))
    flash(t("flash.book_reserved"), "success")
    return redirect(url_for("main.my_reservations"))

@main_bp.route("/me/reservations/<int:res_id>/cancel", methods=["POST"])
@login_required
def cancel_reservation(res_id):
    res = db.session.get(Reservation, res_id) or abort(404)
    if res.user_id != current_user.id:
        abort(403)
    try:
        loan_service.cancel_reservation(res)
        flash(t("flash.reservation_cancelled"), "info")
    except LibraryError as exc:
        flash(t(exc.flash_key, **exc.params), exc.category)
    return redirect(url_for("main.my_reservations"))

@main_bp.route("/me/loans/<int:loan_id>/return", methods=["POST"])
@login_required
def return_book(loan_id):
    loan = db.session.get(Loan, loan_id) or abort(404)
    if loan.user_id != current_user.id:
        abort(403)
    try:
        loan_service.return_loan(loan)
    except LibraryError as exc:
        flash(t(exc.flash_key, **exc.params), exc.category)
        return redirect(url_for("main.my_loans"))
    flash(t("flash.return_registered", title=loan.book.localized_title), "success")
    return redirect(url_for("main.my_loans"))

@main_bp.route("/me/loans")
@login_required
def my_loans():
    active = db.session.query(Loan).filter(
        Loan.user_id == current_user.id,
        Loan.status.in_([LOAN_ACTIVE, LOAN_OVERDUE]),
    ).order_by(Loan.due_date).all()

    history = db.session.query(Loan).filter(
        Loan.user_id == current_user.id, Loan.status == LOAN_RETURNED,
    ).order_by(Loan.return_date.desc()).all()

    return render_template("main/my_loans.html", active=active, history=history)

@main_bp.route("/me/reservations")
@login_required
def my_reservations():
    items = db.session.query(Reservation).filter_by(
        user_id=current_user.id,
    ).order_by(Reservation.reservation_date.desc()).all()
    return render_template("main/my_reservations.html", items=items)
