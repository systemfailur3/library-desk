import os

from flask import Flask, jsonify
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event, text
from sqlalchemy.engine import Engine

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

@event.listens_for(Engine, "connect")
def _enable_sqlite_fk(dbapi_connection, _):

    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:

        pass

def create_app(config_class: str | None = None) -> Flask:
    if config_class is None:
        production = os.environ.get("APP_ENV") == "production"
        config_class = "config.ProductionConfig" if production else "config.Config"

    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be set in production")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app.i18n import LANG_FLAGS, SUPPORTED_LANGS, get_lang, t

    login_manager.login_view = "auth.login"

    login_manager.login_message = "flash.login_required"
    login_manager.login_message_category = "warning"
    login_manager.localize_callback = t

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_i18n():
        return {
            "t": t,
            "current_lang": get_lang(),
            "supported_langs": SUPPORTED_LANGS,
            "lang_flags": LANG_FLAGS,
        }

    from app.admin.routes import admin_bp
    from app.api.routes import api_bp
    from app.auth.routes import auth_bp
    from app.lang import lang_bp
    from app.main.routes import main_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(lang_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    @app.get("/healthz")
    def healthz():
        try:
            db.session.execute(text("SELECT 1"))
        except Exception:
            return jsonify(status="error", database="down"), 503
        return jsonify(status="ok", database="up")

    from app.cli import register_cli
    register_cli(app)

    from app.errors import register_error_handlers
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app
