"""Helper utilities: email dispatch and next-event calculation.

Keeps business logic out of routes and forms.  SMTP is optional;
if credentials are missing the module logs messages instead.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from typing import Any

import pytz

from flask import current_app, url_for


def get_page_content(page: str) -> dict[str, str]:
    """Get all content sections for a page as a key-value dict.
    Uses lazy import to avoid circular dependencies.
    """
    from app.models import PageContent
    rows = PageContent.query.filter_by(page=page).all()
    return {r.section: r.content or "" for r in rows}


def get_hero_image() -> str:
    """Get the hero background image URL from the database.

    Checks the 'home' page content (set via CMS Hero editor),
    then falls back to a default image from Unsplash.
    """
    from app.models import PageContent

    # Check home page content
    row = PageContent.query.filter_by(page="home", section="hero_image").first()
    if row and row.content:
        return row.content

    # Default: church interior with cross
    return "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1920&q=80"


def get_team_members() -> list:
    """Get active team members ordered by display order."""
    from app.models import TeamMember
    return TeamMember.query.filter_by(is_active=True).order_by(TeamMember.order.asc()).all()


def get_active_ministerios_db() -> list:
    """Get active ministries from the database."""
    from app.models import Ministerio
    ministerios = Ministerio.query.filter_by(is_active=True).order_by(Ministerio.order.asc()).all()
    return ministerios

logger = logging.getLogger(__name__)

TZ_COLOMBIA = pytz.timezone("America/Bogota")


def get_next_service() -> datetime:
    """Return the upcoming Sunday 9:00 AM Colombia time.

    If today is Sunday and before 9:00, returns today 9:00 AM;
    otherwise returns next Sunday 9:00 AM.
    """
    now = datetime.now(TZ_COLOMBIA)
    days_ahead = (6 - now.weekday()) % 7  # Sunday = 6
    if days_ahead == 0 and now.hour < 9:
        pass
    elif days_ahead == 0:
        days_ahead = 7
    next_sunday = now + timedelta(days=days_ahead)
    return next_sunday.replace(hour=9, minute=0, second=0, microsecond=0)


def maybe_send_contact_email(payload: dict[str, str]) -> None:
    """Send the contact *payload* via SMTP, or log it if SMTP is unconfigured.

    Raises
    ------
    smtplib.SMTPException
        Propagated to the caller for flash-handling.
    """
    cfg = current_app.config
    host: str | None = cfg.get("SMTP_HOST")
    user: str | None = cfg.get("SMTP_USER")
    to: str | None = cfg.get("SMTP_TO")

    body = (
        f"Nuevo mensaje desde la web de {cfg.get('ORG_NAME', 'La Alianza')}\n\n"
        f"Nombre:    {payload['nombre']}\n"
        f"Email:     {payload['email']}\n"
        f"Teléfono:  {payload.get('telefono', '—')}\n"
        f"Mensaje:\n{payload['mensaje']}\n"
    )

    if not all([host, user, to]):
        logger.info("SMTP not configured — contact message logged:\n%s", body)
        return

    msg = MIMEText(body, _charset="utf-8")
    msg["Subject"] = f"Contacto web — {payload['nombre']}"
    msg["From"] = user
    msg["To"] = to

    context = ssl.create_default_context()
    with smtplib.SMTP(host, int(cfg.get("SMTP_PORT", 587))) as server:
        server.starttls(context=context)
        server.login(user, cfg["SMTP_PASS"])
        server.send_message(msg)


def get_site_settings() -> dict[str, str]:
    """Load all site-wide settings from the database.

    Returns a flat dict of all settings stored under page='settings'.
    Falls back to sensible defaults for any missing or empty keys.
    """
    from app.models import PageContent
    rows = PageContent.query.filter_by(page="settings").all()
    db_settings = {r.section: r.content or "" for r in rows}

    defaults = {
        "org_name": "Iglesia Cristiana La Alianza",
        "org_full_name": "Alianza Cristiana y Misionera en Colombia",
        "sede": "Dolores, Tolima, Colombia",
        "pastor": "[EDITAR: Ps. Nombre Apellido]",
        "direccion": "[EDITAR: Calle Principal #X-XX]",
        "whatsapp": "[EDITAR: +573001234567]",
        "facebook_url": "#",
        "youtube_url": "#",
        "instagram_url": "#",
        "verse_text": "Por tanto, id, y haced discípulos a todas las naciones, bautizándolos en el nombre del Padre, y del Hijo, y del Espíritu Santo",
        "verse_ref": "Mateo 28:19",
        "horario_sabado": "6:00 PM — 9:00 PM",
        "horario_domingo": "9:30 AM — 12:00 PM",
        "horario_miercoles": "7:00 PM — Estudio EFI",
        "logo_filename": "",
        "hero_title": "",
        "hero_subtitle": "",
    }

    # Merge DB values over defaults, but only use DB values that are non-empty
    result = {}
    for key, default_val in defaults.items():
        db_val = db_settings.get(key)
        if db_val and db_val.strip():
            result[key] = db_val
        else:
            result[key] = default_val

    return result


def get_seo_metadata() -> dict[str, dict[str, str]]:
    """Load SEO metadata for all pages from the database.

    Returns a dict keyed by page name, each containing title, description, og_image.
    Only non-empty DB values override defaults.
    """
    from app.models import PageContent
    rows = PageContent.query.filter_by(page="seo").all()
    db_seo = {r.section: r.content or "" for r in rows}

    pages = ["index", "nosotros", "ministerios", "eventos", "contacto"]
    defaults = {
        "index_title": "Iglesia Cristiana La Alianza — Sede Dolores, Tolima",
        "index_description": "Somos una comunidad de fe comprometida con llevar el mensaje de esperanza y amor de Cristo a Dolores, Tolima y toda Colombia.",
        "index_og_image": "/static/img/og-default.jpg",
        "nosotros_title": "Quiénes Somos — Iglesia Cristiana La Alianza",
        "nosotros_description": "Conoce nuestra historia, visión, misión y el equipo pastoral de la Iglesia Cristiana La Alianza en Dolores, Tolima.",
        "nosotros_og_image": "/static/img/og-default.jpg",
        "ministerios_title": "Ministerios — Iglesia Cristiana La Alianza",
        "ministerios_description": "Descubre nuestros ministerios: Alabanza, Juventud, Escuela Dominical, Mujeres y Más. Hay un lugar para ti.",
        "ministerios_og_image": "/static/img/og-default.jpg",
        "eventos_title": "Eventos — Iglesia Cristiana La Alianza",
        "eventos_description": "Calendario de eventos, reuniones y actividades especiales de la Iglesia Cristiana La Alianza en Dolores, Tolima.",
        "eventos_og_image": "/static/img/og-default.jpg",
        "contacto_title": "Contacto — Iglesia Cristiana La Alianza",
        "contacto_description": "Ponte en contacto con nosotros. Estamos ubicados en Dolores, Tolima. Te esperamos con los brazos abiertos.",
        "contacto_og_image": "/static/img/og-default.jpg",
    }

    meta = {}
    for page in pages:
        title = db_seo.get(f"{page}_title", "") or defaults[f"{page}_title"]
        description = db_seo.get(f"{page}_description", "") or defaults[f"{page}_description"]
        og_image = db_seo.get(f"{page}_og_image", "") or defaults[f"{page}_og_image"]
        meta[page] = {
            "title": title,
            "description": description,
            "og_image": og_image,
        }

    return meta
