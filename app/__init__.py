import os
from flask import Flask, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from markupsafe import Markup, escape
from sqlalchemy import event
from sqlalchemy.engine import Engine

from config import config_by_name
from app.extensions import csrf, db, login_manager
from app.routes import (
    auth_bp,
    calendar_bp,
    collections_bp,
    journal_bp,
    main_bp,
    mood_bp,
    settings_bp,
    wishlist_bp,
)
from app.routes.settings import ACCENT_OPTIONS


def create_app(config_name: str | None = None) -> Flask:
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "default")
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Local uploads are for development. Vercel deployments use persistent Blob storage.
    if not os.environ.get("VERCEL"):
        upload_root = app.config["UPLOAD_FOLDER"]
        for sub in ("avatars", "wishlist", "collections", "journal"):
            os.makedirs(os.path.join(upload_root, sub), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        @event.listens_for(Engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):
            if hasattr(dbapi_connection, "execute"):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

    if not app.config.get("TESTING"):
        with app.app_context():
            from app import models as _models  # noqa: F401
            db.create_all()

    @app.get("/static/users/<path:blob_path>")
    @login_required
    def private_upload(blob_path):
        if not blob_path.startswith(f"{current_user.id}/"):
            abort(404)
        try:
            from vercel.blob import sync as blob

            result = blob.get_blob(f"users/{blob_path}", access="private")
        except Exception:
            app.logger.exception("Unable to read private image from Blob storage")
            abort(404)
        if result is None:
            abort(404)
        return Response(
            result.body,
            mimetype=result.metadata.content_type or "application/octet-stream",
            headers={"Cache-Control": "private, max-age=300"},
        )

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(wishlist_bp)
    app.register_blueprint(collections_bp)
    app.register_blueprint(journal_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(mood_bp)
    app.register_blueprint(settings_bp)

    # Template context & filters
    @app.context_processor
    def inject_user_preferences():
        theme_mode = "light"
        accent_key = "dusty_rose"
        currency_symbol = "$"
        if current_user.is_authenticated and current_user.settings:
            theme_mode = current_user.settings.theme_mode or "light"
            accent_key = current_user.settings.accent_color or "dusty_rose"
            currency_symbol = current_user.settings.currency_symbol or "$"

        accent = ACCENT_OPTIONS.get(accent_key, ACCENT_OPTIONS["dusty_rose"])
        return {
            "active_theme": theme_mode,
            "active_accent_key": accent_key,
            "active_accent": accent,
            "currency_symbol": currency_symbol,
        }

    @app.template_filter("format_money")
    def format_money(value, symbol="$"):
        try:
            num = float(value or 0)
        except (TypeError, ValueError):
            num = 0.0
        if symbol in ("Rp", "IDR"):
            return f"{symbol} {num:,.0f}"
        return f"{symbol}{num:,.2f}"

    @app.template_filter("nl2br")
    def nl2br_filter(value):
        if not value:
            return ""
        escaped = escape(value)
        return Markup(str(escaped).replace("\n", "<br>"))

    # Error handlers
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def file_too_large(error):
        flash("Uploaded file is too large (maximum 10 MB).", "error")
        return redirect(request.referrer or url_for("main.dashboard"))

    @app.cli.command("init-db")
    def init_db_command():
        """Create all database tables."""
        with app.app_context():
            db.create_all()
        print("Database tables initialized successfully.")

    return app
