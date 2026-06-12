from __future__ import annotations

import datetime
import logging
import os
import sys
from pathlib import Path
from typing import Any

from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from config import get_config

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

db = SQLAlchemy()
csrf = CSRFProtect()


def create_app(config_override: dict[str, Any] | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(_PROJECT_ROOT / "templates"),
        static_folder=str(_PROJECT_ROOT / "static"),
        static_url_path="/static",
    )

    cfg = get_config()
    app.config.from_object(cfg)

    if config_override:
        app.config.update(config_override)

    # Database
    app.config["SQLALCHEMY_DATABASE_URI"] = cfg.SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    with app.app_context():
        from app.models import Event, PageContent, TeamMember, Ministerio  # noqa: F401
        db.create_all()

    # Upload folder
    os.makedirs(os.path.join(cfg.UPLOAD_FOLDER, "events"), exist_ok=True)

    # Security — disable CSRF for admin routes (password auth is sufficient)
    # IMPORTANT: This before_request MUST be registered BEFORE csrf.init_app()
    # so it runs BEFORE CSRFProtect's own before_request handler.
    @app.before_request
    def disable_csrf_for_admin():
        if request.path.startswith("/admin/"):
            app.config["WTF_CSRF_ENABLED"] = False
        elif not app.config.get("TESTING", False):
            # In production, keep CSRF enabled for public routes
            app.config["WTF_CSRF_ENABLED"] = True

    csrf.init_app(app)

    _configure_logging(app)

    # Register blueprints
    from app.routes import main_bp, contact_bp
    from app.admin_routes import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.template_filter("spanish_month")
    def spanish_month_filter(d: datetime.date) -> str:
        months = ["", "Ene", "Feb", "Mar", "Abr", "May", "Jun",
                   "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
        return months[d.month]

    @app.template_filter("embed_url")
    def embed_url_filter(url: str) -> str:
        if not url:
            return ""
        if "youtube.com/watch" in url:
            import re
            match = re.search(r"(?:v=|/)([a-zA-Z0-9_-]{11})", url)
            if match:
                return f"https://www.youtube.com/embed/{match.group(1)}"
        if "youtu.be/" in url:
            vid = url.rsplit("/", 1)[-1].split("?")[0]
            if vid:
                return f"https://www.youtube.com/embed/{vid}"
        if "vimeo.com/" in url:
            vid = url.rsplit("/", 1)[-1].split("?")[0]
            if vid.isdigit():
                return f"https://player.vimeo.com/video/{vid}"
        return url

    @app.after_request
    def add_no_cache(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    @app.context_processor
    def inject_globals() -> dict[str, Any]:
        from flask import session, url_for
        from app.utils import get_site_settings, get_seo_metadata

        # Load settings from database (fallback to config defaults)
        db_settings = get_site_settings()

        # Build base from config
        base = {k.lower(): v for k, v in cfg.__dict__.items()
                if not k.startswith("_")}

        # Override with DB settings
        base["org_name"] = db_settings["org_name"]
        base["org_full_name"] = db_settings["org_full_name"]
        base["sede"] = db_settings["sede"]
        base["pastor"] = db_settings["pastor"]
        base["direccion"] = db_settings["direccion"]
        base["whatsapp"] = db_settings["whatsapp"]

        # Verse
        base["verse_text"] = db_settings["verse_text"]
        base["verse_ref"] = db_settings["verse_ref"]
        base["verse"] = f'{db_settings["verse_text"]} — {db_settings["verse_ref"]}'

        # Social media
        base["socials"] = {
            "facebook": db_settings["facebook_url"],
            "youtube": db_settings["youtube_url"],
            "instagram": db_settings["instagram_url"],
        }

        # Service hours
        base["horarios"] = {
            "sabado": db_settings["horario_sabado"],
            "domingo": db_settings["horario_domingo"],
            "miercoles": db_settings["horario_miercoles"],
        }

        # Logo
        if db_settings.get("logo_filename"):
            base["logo_url"] = url_for("static", filename=f"uploads/logo/{db_settings['logo_filename']}")
        else:
            base["logo_url"] = url_for("static", filename="img/logo.jpg")

        # Hero titles
        base["hero_title"] = db_settings.get("hero_title", "") or db_settings["org_name"]
        base["hero_subtitle"] = db_settings.get("hero_subtitle", "")

        base["current_year"] = datetime.datetime.now().year
        base["admin_logged_in"] = session.get("admin_logged_in", False)

        # Load SEO metadata and make it available via request
        base["page_meta_all"] = get_seo_metadata()

        return base

    def _render_error(status_code: int) -> tuple[str, int]:
        return render_template(f"pages/{status_code}.html",
                               title=f"Error {status_code}"), status_code

    for code in (404, 500):
        app.errorhandler(code)(lambda e, c=code: _render_error(c))

    app.rate_limit_store: dict[str, list[float]] = {}

    return app


def _configure_logging(app: Flask) -> None:
    handler = logging.StreamHandler(sys.stdout)
    fmt = "[%(asctime)s] %(levelname)s %(name)s — %(message)s"
    handler.setFormatter(logging.Formatter(fmt))
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.DEBUG if app.debug else logging.INFO)
