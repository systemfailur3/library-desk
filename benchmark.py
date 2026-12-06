"""Rough performance check on a bulk-seeded SQLite database.

    python benchmark.py

Numbers depend on the machine, so treat them as a smoke test for regressions,
not as a capacity claim.
"""
import os
import random
import statistics
import tempfile
import time
from datetime import date, timedelta

DB_PATH = os.path.join(tempfile.gettempdir(), "library_bench.db")
os.environ["DATABASE_URL"] = "sqlite:///" + DB_PATH
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

from app import create_app, db  # noqa: E402
from app.models import LOAN_ACTIVE, ROLE_READER, Book, Category, Loan, User  # noqa: E402
from app.services import loans as svc  # noqa: E402

N_BOOKS, N_READERS, N_LOANS = 5000, 100, 200
random.seed(7)


def seed_bulk():
    cats = [Category(name=n) for n in ("Classics", "Sci-Fi", "Non-fiction", "Self-help", "Children")]
    db.session.add_all(cats)
    db.session.flush()

    words = ["Shadows", "Sunlit", "Dark", "Secret", "Return",
             "Kingdom", "Last", "First", "Wanderer", "Bridge"]
    authors = [f"Author {i}" for i in range(200)]
    batch = []
    for i in range(N_BOOKS):
        total = random.choice([1, 2, 3, 5])
        batch.append(Book(
            title=f"{random.choice(words)} {i}", author=random.choice(authors),
            isbn=f"978-00-{i:07d}-0", year=random.randint(1900, 2024),
            category_id=cats[i % 5].id, copies_total=total, copies_available=total,
        ))
        if len(batch) == 1000:
            db.session.add_all(batch)
            db.session.flush()
            batch = []
    db.session.add_all(batch)

    readers = []
    for i in range(N_READERS):
        u = User(username=f"reader{i}", email=f"r{i}@example.com", role=ROLE_READER)
        u.set_password("password1234")
        readers.append(u)
    db.session.add_all(readers)
    db.session.flush()

    for i, b in enumerate(db.session.query(Book).limit(N_LOANS).all()):
        db.session.add(Loan(user_id=readers[i % N_READERS].id, book_id=b.id,
                            due_date=date.today() + timedelta(days=20), status=LOAN_ACTIVE))
        b.copies_available -= 1
    db.session.commit()


def measure(label, fn, n=100):
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    p95 = sorted(times)[max(int(0.95 * n) - 1, 0)]
    print(f"  {label:42s} avg={statistics.mean(times):7.2f} ms   p95={p95:7.2f} ms")


def main():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        t = time.perf_counter()
        seed_bulk()
        elapsed = time.perf_counter() - t
        print(f"seeded {N_BOOKS} books / {N_READERS} readers / {N_LOANS} loans in {elapsed:.1f}s\n")

        print("ORM queries")
        measure("page of 9 books, sorted by title",
                lambda: db.session.query(Book).order_by(Book.title).limit(9).all())
        measure("title search (LIKE)",
                lambda: db.session.query(Book).filter(Book.title.ilike("%shadows%")).limit(9).all())
        measure("filter by category",
                lambda: db.session.query(Book).filter(Book.category_id == 2).limit(9).all())

        print("\nHTTP (Flask test client)")
        c = app.test_client()
        measure("GET /", lambda: c.get("/"), 50)
        measure("GET /?q=shadows", lambda: c.get("/?q=shadows"), 50)
        measure("GET /api/v1/books?per_page=20", lambda: c.get("/api/v1/books?per_page=20"), 50)
        measure("GET /healthz", lambda: c.get("/healthz"), 50)

        print("\nService layer")
        fresh = []
        for i in range(5):
            u = User(username=f"bench{i}", email=f"bench{i}@example.com", role=ROLE_READER)
            u.set_password("password1234")
            fresh.append(u)
        db.session.add_all(fresh)
        db.session.commit()
        free = db.session.query(Book).filter(Book.copies_available > 1).limit(5).all()
        t = time.perf_counter()
        for user, b in zip(fresh, free, strict=False):
            svc.checkout(user, b, 30)
        per_call = (time.perf_counter() - t) * 1000 / 5
        print(f"  5 checkouts (incl. validation + commit)   {per_call:7.2f} ms each")


if __name__ == "__main__":
    main()
