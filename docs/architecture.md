# Architecture

```mermaid
flowchart LR
    Browser -->|HTML forms| Routes[main / admin routes]
    Client -->|JSON| API[api routes]
    Cron -->|flask mark-overdue| CLI
    Routes --> Services[services/loans.py]
    CLI --> Services
    API --> Models
    Services --> Models[(SQLAlchemy models)]
    Models --> DB[(SQLite / Postgres)]
```

## Data model

```mermaid
erDiagram
    USER ||--o{ LOAN : borrows
    USER ||--o{ RESERVATION : waits
    BOOK ||--o{ LOAN : "lent as"
    BOOK ||--o{ RESERVATION : "queued for"
    CATEGORY ||--o{ BOOK : groups
    BOOK {
        int copies_total
        int copies_available "0..copies_total (CHECK)"
    }
    LOAN {
        date due_date
        string status "active | returned | overdue"
    }
    RESERVATION {
        date reservation_date
        string status "active | fulfilled | cancelled"
    }
```

Integrity rules are enforced twice: by `CHECK` constraints in the database
(`copies_available` between 0 and `copies_total`, valid year range, valid status values)
and by the service layer.

## Checkout

```mermaid
sequenceDiagram
    participant R as Route
    participant S as loans.checkout
    participant D as Database
    R->>S: user, book
    S->>D: open loan for this book? open loans < 5?
    S->>D: reservation queue for the book
    alt not in front of the queue and no spare copy
        S-->>R: AllCopiesBorrowed
    else allowed
        S->>D: UPDATE books SET copies_available = copies_available - 1 WHERE id = ? AND copies_available > 0
        alt 0 rows updated
            S-->>R: AllCopiesBorrowed (lost the race)
        else 1 row updated
            S->>D: INSERT loan, mark own reservation fulfilled, COMMIT
            S-->>R: Loan
        end
    end
```
