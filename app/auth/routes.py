from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.forms import ChangePasswordForm, LoginForm, RegisterForm
from app.i18n import t
from app.models import ROLE_READER, User

auth_bp = Blueprint("auth", __name__, template_folder="../templates/auth")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.query(User).filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash(t("flash.login_invalid"), "danger")
        elif not user.is_active:
            flash(t("flash.account_blocked"), "warning")
        else:
            login_user(user, remember=form.remember.data)
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.index"))

    return render_template("auth/login.html", form=form)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            role=ROLE_READER,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash(t("flash.account_created"), "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash(t("flash.logged_out"), "info")
    return redirect(url_for("main.index"))

@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            flash(t("flash.old_password_invalid"), "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash(t("flash.password_changed"), "success")
            return redirect(url_for("main.index"))
    return render_template("auth/change_password.html", form=form)
