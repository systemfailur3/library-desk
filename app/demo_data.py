"""Demo catalogue, readers and loans for local development."""
from datetime import date, timedelta

from app import db
from app.models import (
    LOAN_ACTIVE,
    LOAN_OVERDUE,
    RES_ACTIVE,
    ROLE_ADMIN,
    ROLE_READER,
    Book,
    Category,
    Loan,
    Reservation,
    User,
)

CATEGORIES = [
    ("Powieść klasyczna",   "Classic novel",     "Klassischer Roman",  "Класичний роман"),
    ("Fantastyka",          "Fantasy & Sci-Fi",  "Fantasy & Sci-Fi",   "Фантастика"),
    ("Literatura faktu",    "Non-fiction",       "Sachbuch",           "Документальна література"),
    ("Poradnik",            "Self-help",         "Ratgeber",           "Самовдосконалення"),
    ("Literatura dziecięca","Children's books",  "Kinderbücher",       "Дитяча література"),
    ("Kryminał",            "Crime & Thriller",  "Krimi & Thriller",   "Детектив"),
    ("Biografia",           "Biography",         "Biografie",          "Біографія"),
    ("Informatyka",         "Computer science",  "Informatik",         "Інформатика"),
]

BOOKS = [
    {
        "title": "Pan Tadeusz", "title_en": "Pan Tadeusz",
        "title_de": "Herr Thaddäus", "title_uk": "Пан Тадеуш",
        "author": "Adam Mickiewicz", "isbn": "9788304049992", "year": 1834,
        "cat": 0, "total": 5,
    },
    {
        "title": "Lalka", "title_en": "The Doll",
        "title_de": "Die Puppe", "title_uk": "Лялька",
        "author": "Bolesław Prus", "isbn": "9788304049991", "year": 1890,
        "cat": 0, "total": 2,
    },
    {
        "title": "Solaris", "title_en": "Solaris",
        "title_de": "Solaris", "title_uk": "Соляріс",
        "author": "Stanisław Lem", "isbn": "9780156027601", "year": 1961,
        "cat": 1, "total": 3,
    },
    {
        "title": "Mistrz i Małgorzata", "title_en": "The Master and Margarita",
        "title_de": "Der Meister und Margarita", "title_uk": "Майстер і Маргарита",
        "author": "Mikhail Bulgakov", "isbn": "9780141180144", "year": 1967,
        "cat": 0, "total": 3,
    },
    {
        "title": "Sapiens. Od zwierząt do bogów", "title_en": "Sapiens: A Brief History of Humankind",
        "title_de": "Sapiens: Eine kurze Geschichte der Menschheit",
        "title_uk": "Людина розумна. Історія людства від минулого до майбутнього",
        "author": "Yuval Noah Harari", "isbn": "9780099590088", "year": 2011,
        "cat": 2, "total": 2,
    },
    {
        "title": "Hobbit", "title_en": "The Hobbit",
        "title_de": "Der Hobbit", "title_uk": "Гобіт",
        "author": "J.R.R. Tolkien", "isbn": "9780261103283", "year": 1937,
        "cat": 1, "total": 4,
    },
    {
        "title": "Wiedźmin: Ostatnie życzenie", "title_en": "The Witcher: The Last Wish",
        "title_de": "Der Hexer: Der letzte Wunsch", "title_uk": "Відьмак: Останнє бажання",
        "author": "Andrzej Sapkowski", "isbn": "9780575082441", "year": 1993,
        "cat": 1, "total": 3,
    },
    {
        "title": "Krótka historia czasu", "title_en": "A Brief History of Time",
        "title_de": "Eine kurze Geschichte der Zeit", "title_uk": "Коротка історія часу",
        "author": "Stephen Hawking", "isbn": "9780553380163", "year": 1988,
        "cat": 2, "total": 2,
    },
    {
        "title": "Mały Książę", "title_en": "The Little Prince",
        "title_de": "Der kleine Prinz", "title_uk": "Маленький принц",
        "author": "Antoine de Saint-Exupéry", "isbn": "9780156012195", "year": 1943,
        "cat": 4, "total": 5,
    },
    {
        "title": "Władca Pierścieni: Drużyna Pierścienia",
        "title_en": "The Lord of the Rings: The Fellowship of the Ring",
        "title_de": "Der Herr der Ringe: Die Gefährten",
        "title_uk": "Володар Перснів: Братство Персня",
        "author": "J.R.R. Tolkien", "isbn": "9780547928210", "year": 1954,
        "cat": 1, "total": 3,
    },
    {
        "title": "Zbrodnia i kara", "title_en": "Crime and Punishment",
        "title_de": "Schuld und Sühne", "title_uk": "Злочин і кара",
        "author": "Fyodor Dostoevsky", "isbn": "9780486415871", "year": 1866,
        "cat": 0, "total": 2,
    },
    {
        "title": "Anna Karenina", "title_en": "Anna Karenina",
        "title_de": "Anna Karenina", "title_uk": "Анна Кареніна",
        "author": "Leo Tolstoy", "isbn": "9780143035008", "year": 1877,
        "cat": 0, "total": 2,
    },
    {
        "title": "1984", "title_en": "1984",
        "title_de": "1984", "title_uk": "1984",
        "author": "George Orwell", "isbn": "9780451524935", "year": 1949,
        "cat": 0, "total": 4,
    },
    {
        "title": "Folwark zwierzęcy", "title_en": "Animal Farm",
        "title_de": "Farm der Tiere", "title_uk": "Колгосп тварин",
        "author": "George Orwell", "isbn": "9780451526342", "year": 1945,
        "cat": 0, "total": 3,
    },
    {
        "title": "Diuna", "title_en": "Dune",
        "title_de": "Der Wüstenplanet", "title_uk": "Дюна",
        "author": "Frank Herbert", "isbn": "9780441172719", "year": 1965,
        "cat": 1, "total": 3,
    },
    {
        "title": "Gra Endera", "title_en": "Ender's Game",
        "title_de": "Enders Spiel", "title_uk": "Гра Ендера",
        "author": "Orson Scott Card", "isbn": "9780765342294", "year": 1985,
        "cat": 1, "total": 2,
    },
    {
        "title": "Harry Potter i Kamień Filozoficzny",
        "title_en": "Harry Potter and the Philosopher's Stone",
        "title_de": "Harry Potter und der Stein der Weisen",
        "title_uk": "Гаррі Поттер і філософський камінь",
        "author": "J.K. Rowling", "isbn": "9780747532699", "year": 1997,
        "cat": 4, "total": 5,
    },
    {
        "title": "Dziewczyna z tatuażem", "title_en": "The Girl with the Dragon Tattoo",
        "title_de": "Verblendung", "title_uk": "Дівчина з тату дракона",
        "author": "Stieg Larsson", "isbn": "9780307454546", "year": 2005,
        "cat": 5, "total": 2,
    },
    {
        "title": "Milczenie owiec", "title_en": "The Silence of the Lambs",
        "title_de": "Das Schweigen der Lämmer", "title_uk": "Мовчання ягнят",
        "author": "Thomas Harris", "isbn": "9780312924584", "year": 1988,
        "cat": 5, "total": 2,
    },
    {
        "title": "Steve Jobs", "title_en": "Steve Jobs",
        "title_de": "Steve Jobs", "title_uk": "Стів Джобс",
        "author": "Walter Isaacson", "isbn": "9781451648539", "year": 2011,
        "cat": 6, "total": 2,
    },
    {
        "title": "Elon Musk", "title_en": "Elon Musk",
        "title_de": "Elon Musk", "title_uk": "Ілон Маск",
        "author": "Walter Isaacson", "isbn": "9781982181284", "year": 2023,
        "cat": 6, "total": 2,
    },
    {
        "title": "7 nawyków skutecznego działania",
        "title_en": "The 7 Habits of Highly Effective People",
        "title_de": "Die 7 Wege zur Effektivität",
        "title_uk": "7 звичок надзвичайно ефективних людей",
        "author": "Stephen R. Covey", "isbn": "9780743269513", "year": 1989,
        "cat": 3, "total": 2,
    },
    {
        "title": "Atomowe nawyki", "title_en": "Atomic Habits",
        "title_de": "Die 1%-Methode", "title_uk": "Атомні звички",
        "author": "James Clear", "isbn": "9780735211292", "year": 2018,
        "cat": 3, "total": 4,
    },
    {
        "title": "Czysty kod", "title_en": "Clean Code",
        "title_de": "Clean Code", "title_uk": "Чистий код",
        "author": "Robert C. Martin", "isbn": "9780132350884", "year": 2008,
        "cat": 7, "total": 3,
    },
    {
        "title": "Pragmatyczny programista", "title_en": "The Pragmatic Programmer",
        "title_de": "Der pragmatische Programmierer",
        "title_uk": "Програміст-прагматик",
        "author": "Andrew Hunt, David Thomas", "isbn": "9780201616224", "year": 1999,
        "cat": 7, "total": 2,
    },
    {
        "title": "Wprowadzenie do algorytmów",
        "title_en": "Introduction to Algorithms",
        "title_de": "Algorithmen: Eine Einführung",
        "title_uk": "Вступ до алгоритмів",
        "author": "T. H. Cormen et al.", "isbn": "9780262033848", "year": 2009,
        "cat": 7, "total": 2,
    },
    {
        "title": "Kubuś Puchatek", "title_en": "Winnie-the-Pooh",
        "title_de": "Pu der Bär", "title_uk": "Вінні-Пух",
        "author": "A. A. Milne", "isbn": "9780525444435", "year": 1926,
        "cat": 4, "total": 3,
    },
    {
        "title": "Kroniki Narnii: Lew, Czarownica i stara szafa",
        "title_en": "The Chronicles of Narnia: The Lion, the Witch and the Wardrobe",
        "title_de": "Die Chroniken von Narnia: Der König von Narnia",
        "title_uk": "Хроніки Нарнії: Лев, Біла Відьма та шафа",
        "author": "C.S. Lewis", "isbn": "9780064404990", "year": 1950,
        "cat": 4, "total": 3,
    },
]

def load_demo_data() -> dict | None:
    """Fill an empty database. Returns counts, or None if data already exists."""
    if db.session.query(User).count() > 0:
        return None

    cats = []
    for pl, en, de, uk in CATEGORIES:
        cats.append(Category(name=en, name_pl=pl, name_de=de, name_uk=uk))
    db.session.add_all(cats)
    db.session.flush()

    admin = User(username="admin", email="admin@library.local", role=ROLE_ADMIN)
    admin.set_password("admin123")

    readers = []
    for u, e in [
        ("jan.kowalski", "jan@example.com"),
        ("anna.nowak", "anna@example.com"),
        ("piotr.testowy", "piotr@example.com"),
    ]:
        r = User(username=u, email=e, role=ROLE_READER)
        r.set_password("password1234")
        readers.append(r)

    readers[2].is_active = False
    db.session.add_all([admin, *readers])
    db.session.flush()

    books = []
    for data in BOOKS:
        b = Book(
            title=data["title_en"], title_pl=data["title"],
            title_de=data["title_de"], title_uk=data["title_uk"],
            author=data["author"], isbn=data["isbn"], year=data["year"],
            category_id=cats[data["cat"]].id,
            copies_total=data["total"], copies_available=data["total"],
        )
        books.append(b)
    db.session.add_all(books)
    db.session.flush()

    l1 = Loan(
        user_id=readers[0].id, book_id=books[1].id,
        loan_date=date.today() - timedelta(days=10),
        due_date=date.today() + timedelta(days=20),
        status=LOAN_ACTIVE,
    )
    l2 = Loan(
        user_id=readers[1].id, book_id=books[1].id,
        loan_date=date.today() - timedelta(days=12),
        due_date=date.today() + timedelta(days=18),
        status=LOAN_ACTIVE,
    )
    books[1].copies_available = 0

    l3 = Loan(
        user_id=readers[0].id, book_id=books[3].id,
        loan_date=date.today() - timedelta(days=45),
        due_date=date.today() - timedelta(days=15),
        status=LOAN_OVERDUE,
    )
    books[3].copies_available -= 1

    db.session.add_all([l1, l2, l3])

    r1 = Reservation(
        user_id=readers[1].id, book_id=books[1].id,
        reservation_date=date.today() - timedelta(days=2),
        status=RES_ACTIVE,
    )
    db.session.add(r1)

    db.session.commit()
    return {"books": len(books), "categories": len(cats)}
