import click
from flask import Flask

from app import db
from app.models import ROLE_ADMIN, User


def register_cli(app: Flask) -> None:
    @app.cli.command("seed")
    def seed_command():
        """Load demo books, readers and loans into an empty database."""
        from app.demo_data import load_demo_data

        result = load_demo_data()
        if result is None:
            click.echo("Database already has data, nothing to do.")
            return
        click.echo(f"Loaded {result['books']} books in {result['categories']} categories.")
        click.echo("admin / admin123   (staff desk)")
        click.echo("jan.kowalski / password1234   (reader)")

    @app.cli.command("mark-overdue")
    def mark_overdue_command():
        """Flag active loans past their due date. Run it daily (cron)."""
        from app.services.loans import mark_overdue

        click.echo(f"{mark_overdue()} loan(s) marked overdue")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin_command(username, email, password):
        """Create a staff account."""
        if db.session.query(User).filter_by(username=username).first():
            raise click.ClickException("username already exists")
        user = User(username=username, email=email, role=ROLE_ADMIN)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"admin '{username}' created")
