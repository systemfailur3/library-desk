import pytest

from app import create_app


def test_healthz(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "database": "up"}


def test_api_lists_and_filters_books(client, book, unavailable_book):
    data = client.get("/api/v1/books").get_json()
    assert data["total"] == 2
    assert {b["title"] for b in data["items"]} == {"The Doll", "Solaris"}

    found = client.get("/api/v1/books?q=prus").get_json()
    assert [b["title"] for b in found["items"]] == ["The Doll"]
    assert found["items"][0]["available"] is True


def test_api_pagination_is_capped(client, book):
    data = client.get("/api/v1/books?per_page=9999&page=-4").get_json()
    assert data["page"] == 1 and len(data["items"]) == 1


def test_api_book_detail_and_404(client, book):
    assert client.get(f"/api/v1/books/{book.id}").get_json()["author"] == "Boleslaw Prus"
    assert client.get("/api/v1/books/9999").status_code == 404


def test_cli_mark_overdue(app):
    result = app.test_cli_runner().invoke(args=["mark-overdue"])
    assert result.exit_code == 0
    assert "0 loan(s) marked overdue" in result.output


def test_cli_create_admin_and_duplicate(app):
    runner = app.test_cli_runner()
    args = ["create-admin", "--username", "boss", "--email", "b@x.local",
            "--password", "longpassword1"]
    assert runner.invoke(args=args).exit_code == 0
    assert runner.invoke(args=args).exit_code != 0


def test_production_requires_secret_key(monkeypatch):
    import config

    monkeypatch.setattr(config.ProductionConfig, "SECRET_KEY", None)
    with pytest.raises(RuntimeError):
        create_app("config.ProductionConfig")


def test_cli_seed_loads_demo_data_once(app, client):
    runner = app.test_cli_runner()
    first = runner.invoke(args=["seed"])
    assert first.exit_code == 0 and "Loaded" in first.output
    assert client.get("/api/v1/books").get_json()["total"] > 10
    assert "nothing to do" in runner.invoke(args=["seed"]).output
