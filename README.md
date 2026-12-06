# Library Desk

A library system where the interesting part is not the CRUD but the rules:
who gets the last copy, who is first in line, and what happens when two people click "Borrow" at the same moment.

Flask + SQLAlchemy, server-rendered, works offline (all assets are bundled), UI in English, Polish, German and Ukrainian.

![Catalogue](docs/screenshots/catalogue.png)

<table>
  <tr>
    <td><img src="docs/screenshots/loans.png" alt="Reader loans"></td>
    <td><img src="docs/screenshots/staff.png" alt="Staff desk"></td>
  </tr>
  <tr>
    <td align="center">Reader: loans with overdue tracking</td>
    <td align="center">Staff desk</td>
  </tr>
</table>

## What it does

- **Catalogue**: search by title or author, filter by category, pagination, per-language titles.
  Books without a cover get a generated one (colour derived from the ISBN), so the grid never looks broken.
- **Readers**: sign up, borrow (max 5 at once, 30 days by default), return, reserve, cancel a reservation.
- **Staff desk**: manage books, categories and readers, register loans and returns, block accounts.
- **Fair reservations**: when a book comes back, the free copy belongs to the first person in the
  queue. Someone walking in cannot grab it, even though it is physically on the shelf.
- **No overselling**: the last copy is taken with a single guarded `UPDATE ... WHERE copies_available > 0`,
  so two simultaneous requests cannot both win.
- **Overdue tracking**: `flask mark-overdue` flags late loans (meant for a daily cron).
- **JSON API** for the catalogue and a `/healthz` endpoint for monitoring.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

export FLASK_APP=run.py
flask seed          # demo books, readers, loans
flask run
```

Demo logins: `admin / admin123` (staff), `jan.kowalski / password1234` (reader).

With Docker:

```bash
cp .env.example .env     # set SECRET_KEY
docker compose up --build
```

In production mode (`APP_ENV=production`, which the image sets) the app refuses to start
without `SECRET_KEY`.

## API

| Endpoint | Description |
|---|---|
| `GET /api/v1/books?q=&category=&page=&per_page=` | Paginated catalogue (`per_page` capped at 50) |
| `GET /api/v1/books/<id>` | One book with availability and translated titles |
| `GET /healthz` | `200` when the database answers, `503` otherwise |

## CLI

```bash
flask seed           # load demo data into an empty database
flask mark-overdue   # flag loans past their due date
flask create-admin   # create a staff account
```

## Design notes

**One place for the rules.** Checkout, return, reserve and cancel are functions in
`app/services/loans.py`. Routes catch the domain errors (`AllCopiesBorrowed`,
`LoanLimitReached`, ...) and turn them into translated flash messages. The staff desk and the
reader view call the same `checkout()`, which used to be two copies of the same logic.

**Queue before shelf.** `checkout()` computes the reservation queue for the book and only lets
a reader through if they are among the first `copies_available` people in it, or if there are more
free copies than people waiting.

**Guarded counters.** Copy counts change with SQL-level updates, not read-modify-write in Python.
Returns use a `CASE` so the count can never exceed the total.

**Language model.** English is the base language of every title, category and description.
Polish, German and Ukrainian are optional translations; a missing translation falls back to English.

More in [docs/architecture.md](docs/architecture.md).

## Tests

```bash
pytest --cov=app
```

47 tests, about 86% coverage. They cover auth, catalogue search, loans through the HTTP layer,
the queue fairness rule, the loan limit, the last-copy guard, overdue marking, the API,
the CLI and the production config check. CI runs ruff and pytest on Python 3.11, 3.12 and 3.13.

## Performance

`python benchmark.py` seeds 5000 books and measures typical operations
(SQLite on a small cloud VM, Flask test client, so no network):

| Operation | avg | p95 |
|---|---|---|
| Catalogue page (9 books, sorted) | 0.18 ms | 0.23 ms |
| Title search (`LIKE`) | 0.21 ms | 0.25 ms |
| `GET /` | 2.6 ms | 2.3 ms |
| `GET /?q=shadows` | 5.7 ms | 7.7 ms |
| `GET /api/v1/books?per_page=20` | 2.0 ms | 3.0 ms |
| Checkout (validation + commit) | 6.0 ms | n/a |

`LIKE '%term%'` cannot use an index, so search is a full scan. It is fine at this size; past a
few hundred thousand rows I would move to SQLite FTS5 or Postgres `pg_trgm`.

## Limitations

- Schema is created with `create_all()`, there are no migrations yet (Alembic is the next step).
- No fines or e-mail reminders; overdue loans are only flagged.
- SQLite by default. The atomic update works on Postgres too, but I have only tested SQLite.

## License

MIT
