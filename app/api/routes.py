"""Read-only JSON API for the catalogue (handy for integrations and monitoring)."""
from flask import Blueprint, abort, jsonify, request
from sqlalchemy import or_

from app import db
from app.models import Book

api_bp = Blueprint("api", __name__)
MAX_PER_PAGE = 50


def _book(b: Book) -> dict:
    translations = {
        lang: b_title
        for lang, b_title in (("pl", b.title_pl), ("de", b.title_de), ("uk", b.title_uk))
        if b_title
    }
    return {
        "id": b.id,
        "title": b.title,
        "titles": translations,
        "author": b.author,
        "isbn": b.isbn,
        "year": b.year,
        "category": b.category.name if b.category else None,
        "copies_total": b.copies_total,
        "copies_available": b.copies_available,
        "available": b.is_available,
    }


@api_bp.get("/books")
def list_books():
    q = (request.args.get("q") or "").strip()
    category = request.args.get("category", type=int)
    page = max(request.args.get("page", default=1, type=int), 1)
    per_page = min(max(request.args.get("per_page", default=20, type=int), 1), MAX_PER_PAGE)

    query = db.session.query(Book)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Book.title.ilike(like), Book.author.ilike(like)))
    if category:
        query = query.filter(Book.category_id == category)
    pagination = query.order_by(Book.title).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify(
        items=[_book(b) for b in pagination.items],
        page=pagination.page,
        pages=pagination.pages,
        total=pagination.total,
    )


@api_bp.get("/books/<int:book_id>")
def get_book(book_id: int):
    book = db.session.get(Book, book_id) or abort(404)
    return jsonify(_book(book))
