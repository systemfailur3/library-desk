"""Testy modulu autoryzacji."""
from app import db
from app.models import User
from tests.conftest import login


def test_password_hash_is_not_plain():
    u = User(username="u", email="u@x", role="reader")
    u.set_password("tajne123")
    assert u.password_hash != "tajne123"
    assert u.check_password("tajne123") is True
    assert u.check_password("zle") is False


def test_register_creates_user(client, app):
    resp = client.post("/auth/register", data={
        "username": "nowak", "email": "nowak@example.com",
        "password": "password1234", "password2": "password1234",
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert db.session.query(User).filter_by(username="nowak").count() == 1


def test_register_rejects_short_password(client, app):
    resp = client.post("/auth/register", data={
        "username": "x", "email": "x@example.com",
        "password": "krot", "password2": "krot",
    })
    assert resp.status_code == 200
    assert db.session.query(User).count() == 0


def test_register_rejects_duplicate_username(client, reader_user):
    resp = client.post("/auth/register", data={
        "username": "reader1", "email": "inny@example.com",
        "password": "password1234", "password2": "password1234",
    })
    assert resp.status_code == 200
    assert db.session.query(User).count() == 1


def test_login_with_correct_credentials(client, reader_user):
    resp = login(client, "reader1", "password1234")
    assert resp.status_code == 200
    assert b"Wyloguj" in resp.data or b"reader1" in resp.data


def test_login_with_wrong_password(client, reader_user):
    resp = login(client, "reader1", "wrong-password")
    assert resp.status_code == 200
    # Po nieudanym logowaniu nadal widzimy formularz logowania.
    assert b"Logowanie" in resp.data or b"login" in resp.data.lower()


def test_login_blocked_account(client, reader_user, app):
    reader_user.is_active = False
    db.session.commit()
    resp = login(client, "reader1", "password1234")
    assert resp.status_code == 200
    # Nie pojawia sie link "Wyloguj" przy zablokowanym koncie.
    assert b"Wyloguj" not in resp.data


def test_admin_required_for_anonymous(client):
    resp = client.get("/admin/", follow_redirects=False)
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_admin_required_for_reader(client, reader_user):
    login(client, "reader1", "password1234")
    resp = client.get("/admin/")
    assert resp.status_code == 403


def test_admin_required_pass_for_admin(client, admin_user):
    login(client, "admin", "admin123")
    resp = client.get("/admin/")
    assert resp.status_code == 200
