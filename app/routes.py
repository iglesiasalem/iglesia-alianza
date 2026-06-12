"""Route blueprints: main pages and contact form.

- main_bp: static pages (index, nosotros, ministerios, eventos)
- contact_bp: GET/POST with WTForms validation, rate-limit,
  optional SMTP dispatch, and flash messages.
"""

from __future__ import annotations

import logging
import time
from datetime import date
from typing import Any

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for, send_from_directory)

from app.forms import ContactForm
from app.models import Event, PageContent, TeamMember, Ministerio
from app.utils import (get_page_content, get_hero_image, get_team_members,
                         get_active_ministerios_db, maybe_send_contact_email,
                         get_seo_metadata)

logger = logging.getLogger(__name__)

main_bp = Blueprint("main", __name__)
contact_bp = Blueprint("contact", __name__)


def _meta(page: str) -> dict[str, str]:
    """Return SEO metadata for *page* from DB, falling back to defaults.

    Loads fresh metadata on every request so CMS changes take effect
    immediately without server restart.
    """
    all_meta = get_seo_metadata()
    defaults = {
        "title": "Iglesia Cristiana La Alianza — Sede Dolores, Tolima",
        "description": "Somos una comunidad de fe comprometida con llevar el mensaje de esperanza y amor de Cristo.",
        "og_image": "/static/img/og-default.jpg",
    }
    return all_meta.get(page, defaults)


# ── SEO files ──────────────────────────────────────────────────────────

@main_bp.route("/robots.txt")
def robots_txt():
    """Serve robots.txt from the static folder."""
    return send_from_directory(current_app.static_folder, "robots.txt")

@main_bp.route("/sitemap.xml")
def sitemap_xml():
    """Serve sitemap.xml from the static folder."""
    return send_from_directory(current_app.static_folder, "sitemap.xml")


# ── Main pages ───────────────────────────────────────────────────────

@main_bp.route("/")
def index() -> str:
    """Render landing page with hero, countdown, and service cards."""
    hero_image = get_hero_image()
    return render_template("pages/index.html", meta=_meta("index"),
                           hero_image=hero_image)


@main_bp.route("/nosotros")
def nosotros() -> str:
    """Render 'About us' page with church history and beliefs."""
    page_content = get_page_content("nosotros")
    team_members = get_team_members()
    return render_template("pages/nosotros.html", meta=_meta("nosotros"),
                           page_content=page_content, team_members=team_members)


@main_bp.route("/ministerios")
def ministerios() -> str:
    """Render ministries listing page."""
    ministerios_list = get_active_ministerios_db()
    return render_template("pages/ministerios.html", meta=_meta("ministerios"),
                           ministerios=ministerios_list)


@main_bp.route("/eventos")
def eventos() -> str:
    """Render events & calendar page with database events."""
    today = date.today()
    upcoming = (Event.query
                .filter(Event.event_date >= today)
                .order_by(Event.event_date.asc())
                .all())
    past = (Event.query
            .filter(Event.event_date < today)
            .order_by(Event.event_date.desc())
            .all())
    return render_template("pages/eventos.html", meta=_meta("eventos"),
                           upcoming_events=upcoming, past_events=past)


# ── Contact ──────────────────────────────────────────────────────────

@contact_bp.route("/contacto", methods=["GET", "POST"])
def contacto() -> Any:
    """Handle contact form display and submission.

    GET  → render form.
    POST → validate via WTForms, rate-limit by IP, optionally
           send email via SMTP, then redirect with flash message.
    """
    form = ContactForm()

    page_content = get_page_content("contacto")

    if request.method == "POST" and form.validate_on_submit():
        client_ip: str = request.remote_addr or "unknown"

        if _is_rate_limited(client_ip):
            logger.warning("Rate-limit hit for IP %s", client_ip)
            flash("Has enviado muchos mensajes. Intenta de nuevo en un minuto.", "error")
            return render_template("pages/contacto.html", form=form, meta=_meta("contacto"),
                                   page_content=page_content)

        _record_request(client_ip)

        payload = {
            "nombre": form.nombre.data or "",
            "email": form.email.data or "",
            "telefono": form.telefono.data or "",
            "mensaje": form.mensaje.data or "",
        }
        try:
            maybe_send_contact_email(payload)
            flash("¡Mensaje enviado con éxito! Te responderemos pronto.", "success")
        except Exception:
            logger.exception("Failed to dispatch contact email")
            flash("Ocurrió un error al enviar tu mensaje. Intenta más tarde.", "error")

        return redirect(url_for("contact.contacto"))

    return render_template("pages/contacto.html", form=form, meta=_meta("contacto"),
                           page_content=page_content)


# ── In-memory rate limiting ──────────────────────────────────────────

def _is_rate_limited(ip: str) -> bool:
    """Check if *ip* has exceeded the max requests in the time window."""
    store: dict[str, list[float]] = current_app.rate_limit_store
    now = time.time()
    window = current_app.config.get("RATE_LIMIT_WINDOW", 60)
    max_req = current_app.config.get("RATE_LIMIT_MAX", 5)

    timestamps = store.get(ip, [])
    timestamps = [t for t in timestamps if now - t < window]
    store[ip] = timestamps

    return len(timestamps) >= max_req


def _record_request(ip: str) -> None:
    """Record a request timestamp for *ip*."""
    store: dict[str, list[float]] = current_app.rate_limit_store
    store.setdefault(ip, []).append(time.time())
