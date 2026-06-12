from __future__ import annotations

import logging
import os
import uuid
from datetime import date, datetime
from functools import wraps
from typing import Any

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, send_from_directory, session, url_for)

from app import db, csrf
from app.models import Event, PageContent, TeamMember, Ministerio
from app.utils import get_site_settings, get_seo_metadata

logger = logging.getLogger(__name__)

admin_bp = Blueprint("admin", __name__, template_folder="../templates/admin")


# ── Auth helpers ──────────────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin.login", next=request.url))
        return f(*args, **kwargs)
    return decorated


# ── Login / Logout ───────────────────────────────────────────────────

@admin_bp.route("/login", methods=["GET", "POST"])
@csrf.exempt
def login():
    if session.get("admin_logged_in"):
        return redirect(url_for("admin.events"))

    if request.method == "POST":
        password = request.form.get("password", "")
        admin_pass = current_app.config.get("ADMIN_PASSWORD", "admin123")
        if password == admin_pass:
            session["admin_logged_in"] = True
            session.permanent = True
            flash("Bienvenido al panel de administración.", "success")
            # Handle AJAX vs normal request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return redirect(url_for("admin.cms_dashboard"))
            return redirect(url_for("admin.cms_dashboard"))
        else:
            flash("Contraseña incorrecta.", "error")
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return render_template("admin/login_ajax.html")

    # GET requests redirect to home — the login is done via modal
    return redirect(url_for("main.index"))


@admin_bp.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    flash("Sesión cerrada.", "success")
    return redirect(url_for("main.index"))


# ── File helpers ─────────────────────────────────────────────────────

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _save_image(file) -> str | None:
    if not file or not file.filename:
        return None
    if not _allowed_file(file.filename):
        return None
    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "events")
    os.makedirs(upload_dir, exist_ok=True)
    file.save(os.path.join(upload_dir, filename))
    return filename


def _delete_image(filename: str | None) -> None:
    if not filename:
        return
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], "events", filename)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        logger.warning("Could not delete image: %s", path)


# ── Events CRUD ──────────────────────────────────────────────────────

@admin_bp.route("/")
@admin_required
def index():
    return redirect(url_for("admin.events"))


@admin_bp.route("/events")
@admin_required
def events():
    page = request.args.get("page", 1, type=int)
    per_page = 20
    filter_by = request.args.get("filter", "all")

    query = Event.query.order_by(Event.event_date.desc())

    if filter_by == "upcoming":
        query = query.filter(Event.event_date >= date.today())
    elif filter_by == "past":
        query = query.filter(Event.event_date < date.today())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    events_list = pagination.items

    return render_template("admin/events.html",
                           events=events_list,
                           pagination=pagination,
                           filter=filter_by)


@admin_bp.route("/events/nuevo", methods=["GET", "POST"])
@admin_required
def event_new():
    if request.method == "POST":
        return _save_event(None)
    return render_template("admin/event_form.html", event=None, title="Nuevo Evento")


@admin_bp.route("/events/<int:event_id>/editar", methods=["GET", "POST"])
@admin_required
def event_edit(event_id: int):
    event = db.session.get(Event, event_id)
    if not event:
        flash("Evento no encontrado.", "error")
        return redirect(url_for("admin.events"))
    if request.method == "POST":
        return _save_event(event)
    return render_template("admin/event_form.html", event=event, title="Editar Evento")


def _save_event(event: Event | None) -> Any:
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    event_date_str = request.form.get("event_date", "").strip()
    event_time = request.form.get("event_time", "").strip()
    location = request.form.get("location", "").strip()
    video_url = request.form.get("video_url", "").strip()
    is_featured = request.form.get("is_featured") == "on"

    errors = []
    if not title:
        errors.append("El título es obligatorio.")
    if not event_date_str:
        errors.append("La fecha es obligatoria.")

    if errors:
        for e in errors:
            flash(e, "error")
        return render_template("admin/event_form.html",
                               event=event,
                               title="Nuevo Evento" if event is None else "Editar Evento")

    try:
        event_date = datetime.strptime(event_date_str, "%Y-%m-%d").date()
    except ValueError:
        flash("Formato de fecha inválido.", "error")
        return render_template("admin/event_form.html",
                               event=event,
                               title="Nuevo Evento" if event is None else "Editar Evento")

    if event is None:
        event = Event()

    event.title = title
    event.description = description
    event.event_date = event_date
    event.event_time = event_time or None
    event.location = location or None
    event.video_url = video_url or None
    event.is_featured = is_featured

    # Image upload
    if "image" in request.files:
        file = request.files["image"]
        if file and file.filename:
            _delete_image(event.image_filename)
            filename = _save_image(file)
            if filename:
                event.image_filename = filename
            else:
                flash("Formato de imagen no válido. Usa PNG, JPG, JPEG, GIF o WEBP.", "error")

    # Remove image
    if request.form.get("remove_image") == "1":
        _delete_image(event.image_filename)
        event.image_filename = None

    if event.id is None:
        db.session.add(event)

    db.session.commit()
    flash(f"Evento «{event.title}» guardado con éxito.", "success")
    return redirect(url_for("admin.events"))


@admin_bp.route("/events/<int:event_id>/eliminar", methods=["POST"])
@admin_required
def event_delete(event_id: int):
    event = db.session.get(Event, event_id)
    if not event:
        flash("Evento no encontrado.", "error")
        return redirect(url_for("admin.events"))

    _delete_image(event.image_filename)
    title = event.title
    db.session.delete(event)
    db.session.commit()
    flash(f"Evento «{title}» eliminado.", "success")
    return redirect(url_for("admin.events"))


@admin_bp.route("/events/limpiar-pasados", methods=["POST"])
@admin_required
def clean_past_events():
    past = Event.query.filter(Event.event_date < date.today()).all()
    count = len(past)
    for e in past:
        _delete_image(e.image_filename)
        db.session.delete(e)
    db.session.commit()
    flash(f"Se eliminaron {count} evento(s) pasados.", "success")
    return redirect(url_for("admin.events"))


# ═══════════════════════════════════════════════════════════════════
# CMS — Content Management
# ═══════════════════════════════════════════════════════════════════

@admin_bp.route("/cms")
@admin_required
def cms_dashboard():
    """CMS main dashboard with overview of all sections."""
    return render_template("admin/cms_dashboard.html")


# ── Helper: get/set page content ──────────────────────────────────

def _get_content(page: str) -> dict[str, str]:
    """Get all content sections for a page as a key-value dict."""
    rows = PageContent.query.filter_by(page=page).all()
    return {r.section: r.content or "" for r in rows}


def _set_content(page: str, section: str, content: str) -> None:
    """Set or update a content section for a page."""
    row = PageContent.query.filter_by(page=page, section=section).first()
    if row:
        row.content = content
    else:
        row = PageContent(page=page, section=section, content=content)
        db.session.add(row)


def _uploads_path(subdir: str = "") -> str:
    """Get the uploads directory, creating it if needed."""
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], subdir)
    os.makedirs(path, exist_ok=True)
    return path


# ── Hero (Home page background) ───────────────────────────────────

@admin_bp.route("/cms/hero", methods=["GET", "POST"])
@admin_required
def cms_hero():
    if request.method == "POST":
        bg_url = request.form.get("bg_url", "").strip()

        # Handle image removal
        if request.form.get("remove_image") == "1":
            bg_url = ""

        # Handle image upload
        if "bg_image" in request.files:
            file = request.files["bg_image"]
            if file and file.filename:
                ext = file.filename.rsplit(".", 1)[1].lower() if "." in file.filename else "jpg"
                if ext in {"png", "jpg", "jpeg", "gif", "webp"}:
                    filename = f"hero_{uuid.uuid4().hex}.{ext}"
                    file.save(os.path.join(_uploads_path("cms"), filename))
                    bg_url = url_for("static", filename=f"uploads/cms/{filename}")

        _set_content("home", "hero_image", bg_url)
        db.session.commit()
        flash("Imagen de fondo del hero actualizada.", "success")
        return redirect(url_for("admin.cms_hero"))

    content = _get_content("home")
    settings = get_site_settings()
    return render_template("admin/cms_hero.html", content=content, settings=settings)


# ── Nosotros (About page) ─────────────────────────────────────────

@admin_bp.route("/cms/nosotros", methods=["GET", "POST"])
@admin_required
def cms_nosotros():
    if request.method == "POST":
        for section in ["historia", "vision", "mision", "creencias"]:
            val = request.form.get(section, "").strip()
            _set_content("nosotros", section, val)
        db.session.commit()
        flash("Contenido de Nosotros actualizado.", "success")
        return redirect(url_for("admin.cms_nosotros"))

    content = _get_content("nosotros")
    team_members = TeamMember.query.order_by(TeamMember.order.asc()).all()
    return render_template("admin/cms_nosotros.html", content=content,
                           team_members=team_members)


# ── Team Members CRUD ─────────────────────────────────────────────

@admin_bp.route("/cms/team/new", methods=["GET", "POST"])
@admin_required
def team_new():
    if request.method == "POST":
        return _save_team_member(None)
    return render_template("admin/team_form.html", member=None, title="Nuevo Miembro")


@admin_bp.route("/cms/team/<int:member_id>/edit", methods=["GET", "POST"])
@admin_required
def team_edit(member_id: int):
    member = db.session.get(TeamMember, member_id)
    if not member:
        flash("Miembro no encontrado.", "error")
        return redirect(url_for("admin.cms_nosotros"))
    if request.method == "POST":
        return _save_team_member(member)
    return render_template("admin/team_form.html", member=member, title="Editar Miembro")


@admin_bp.route("/cms/team/<int:member_id>/delete", methods=["POST"])
@admin_required
def team_delete(member_id: int):
    member = db.session.get(TeamMember, member_id)
    if not member:
        flash("Miembro no encontrado.", "error")
        return redirect(url_for("admin.cms_nosotros"))
    _delete_member_photo(member.photo_filename)
    name = member.name
    db.session.delete(member)
    db.session.commit()
    flash(f"Miembro «{name}» eliminado.", "success")
    return redirect(url_for("admin.cms_nosotros"))


def _save_team_member(member: TeamMember | None) -> Any:
    name = request.form.get("name", "").strip()
    role = request.form.get("role", "").strip()
    description = request.form.get("description", "").strip()
    order = request.form.get("order", 0, type=int)
    is_active = request.form.get("is_active") == "on"

    if not name:
        flash("El nombre es obligatorio.", "error")
        return render_template("admin/team_form.html", member=member,
                               title="Nuevo Miembro" if member is None else "Editar Miembro")

    if member is None:
        member = TeamMember()

    member.name = name
    member.role = role or None
    member.description = description or None
    member.order = order
    member.is_active = is_active

    if "photo" in request.files:
        file = request.files["photo"]
        if file and file.filename:
            _delete_member_photo(member.photo_filename)
            ext = file.filename.rsplit(".", 1)[1].lower() if "." in file.filename else "jpg"
            if ext in {"png", "jpg", "jpeg", "gif", "webp"}:
                filename = f"team_{uuid.uuid4().hex}.{ext}"
                file.save(os.path.join(_uploads_path("team"), filename))
                member.photo_filename = filename
            else:
                flash("Formato de imagen no válido. Usa PNG, JPG, JPEG, GIF o WEBP.", "error")

    if request.form.get("remove_photo") == "1":
        _delete_member_photo(member.photo_filename)
        member.photo_filename = None

    if member.id is None:
        db.session.add(member)
    db.session.commit()
    flash(f"Miembro «{member.name}» guardado.", "success")
    return redirect(url_for("admin.cms_nosotros"))


def _delete_member_photo(filename: str | None) -> None:
    if not filename:
        return
    path = os.path.join(_uploads_path("team"), filename)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        logger.warning("Could not delete photo: %s", path)


# ── Ministerios CRUD ──────────────────────────────────────────────

@admin_bp.route("/cms/ministerios")
@admin_required
def cms_ministerios():
    ministerios = Ministerio.query.order_by(Ministerio.order.asc()).all()
    content = _get_content("ministerios")
    return render_template("admin/cms_ministerios.html", ministerios=ministerios,
                           content=content)


@admin_bp.route("/cms/ministerios/new", methods=["GET", "POST"])
@admin_required
def ministerio_new():
    if request.method == "POST":
        return _save_ministerio(None)
    return render_template("admin/ministerio_form.html", ministerio=None, title="Nuevo Ministerio")


@admin_bp.route("/cms/ministerios/<int:mid>/edit", methods=["GET", "POST"])
@admin_required
def ministerio_edit(mid: int):
    ministerio = db.session.get(Ministerio, mid)
    if not ministerio:
        flash("Ministerio no encontrado.", "error")
        return redirect(url_for("admin.cms_ministerios"))
    if request.method == "POST":
        return _save_ministerio(ministerio)
    return render_template("admin/ministerio_form.html", ministerio=ministerio,
                           title="Editar Ministerio")


@admin_bp.route("/cms/ministerios/<int:mid>/delete", methods=["POST"])
@admin_required
def ministerio_delete(mid: int):
    ministerio = db.session.get(Ministerio, mid)
    if not ministerio:
        flash("Ministerio no encontrado.", "error")
        return redirect(url_for("admin.cms_ministerios"))
    name = ministerio.name
    db.session.delete(ministerio)
    db.session.commit()
    flash(f"Ministerio «{name}» eliminado.", "success")
    return redirect(url_for("admin.cms_ministerios"))


def _save_ministerio(ministerio: Ministerio | None) -> Any:
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    area = request.form.get("area", "").strip()
    schedule = request.form.get("schedule", "").strip()
    leader = request.form.get("leader", "").strip()
    color = request.form.get("color", "").strip()
    order = request.form.get("order", 0, type=int)
    is_active = request.form.get("is_active") == "on"

    if not name:
        flash("El nombre es obligatorio.", "error")
        return render_template("admin/ministerio_form.html", ministerio=ministerio,
                               title="Nuevo Ministerio" if ministerio is None else "Editar Ministerio")

    if ministerio is None:
        ministerio = Ministerio()

    ministerio.name = name
    ministerio.description = description or None
    ministerio.area = area or None
    ministerio.schedule = schedule or None
    ministerio.leader = leader or None
    ministerio.color = color or None
    ministerio.order = order
    ministerio.is_active = is_active

    if ministerio.id is None:
        db.session.add(ministerio)
    db.session.commit()
    flash(f"Ministerio «{ministerio.name}» guardado.", "success")
    return redirect(url_for("admin.cms_ministerios"))


# ── Contacto editor ───────────────────────────────────────────────

@admin_bp.route("/cms/contacto", methods=["GET", "POST"])
@admin_required
def cms_contacto():
    if request.method == "POST":
        for section in ["info_adicional", "map_url"]:
            val = request.form.get(section, "").strip()
            _set_content("contacto", section, val)
        db.session.commit()
        flash("Información de contacto actualizada.", "success")
        return redirect(url_for("admin.cms_contacto"))

    content = _get_content("contacto")
    return render_template("admin/cms_contacto.html", content=content)


# ═══════════════════════════════════════════════════════════════════
# Configuración General
# ═══════════════════════════════════════════════════════════════════

@admin_bp.route("/cms/settings", methods=["GET", "POST"])
@admin_required
def cms_settings():
    """Edit all site-wide settings (name, address, hours, social, verse, logo)."""
    if request.method == "POST":
        # Church info
        _set_setting("org_name", request.form.get("org_name", "").strip())
        _set_setting("org_full_name", request.form.get("org_full_name", "").strip())
        _set_setting("sede", request.form.get("sede", "").strip())
        _set_setting("pastor", request.form.get("pastor", "").strip())
        _set_setting("direccion", request.form.get("direccion", "").strip())
        _set_setting("whatsapp", request.form.get("whatsapp", "").strip())

        # Social media
        _set_setting("facebook_url", request.form.get("facebook_url", "").strip())
        _set_setting("youtube_url", request.form.get("youtube_url", "").strip())
        _set_setting("instagram_url", request.form.get("instagram_url", "").strip())

        # Service hours
        _set_setting("horario_sabado", request.form.get("horario_sabado", "").strip())
        _set_setting("horario_domingo", request.form.get("horario_domingo", "").strip())
        _set_setting("horario_miercoles", request.form.get("horario_miercoles", "").strip())

        # Verse
        _set_setting("verse_text", request.form.get("verse_text", "").strip())
        _set_setting("verse_ref", request.form.get("verse_ref", "").strip())

        # Hero title/subtitle
        _set_setting("hero_title", request.form.get("hero_title", "").strip())
        _set_setting("hero_subtitle", request.form.get("hero_subtitle", "").strip())

        # Logo upload
        if "logo" in request.files:
            file = request.files["logo"]
            if file and file.filename:
                _delete_setting_file("logo")
                ext = file.filename.rsplit(".", 1)[1].lower() if "." in file.filename else "jpg"
                if ext in {"png", "jpg", "jpeg", "gif", "webp"}:
                    filename = f"logo_{uuid.uuid4().hex}.{ext}"
                    file.save(os.path.join(_uploads_path("logo"), filename))
                    _set_setting("logo_filename", filename)
                else:
                    flash("Formato de logo no válido. Usa PNG, JPG, JPEG, GIF o WEBP.", "error")

        if request.form.get("remove_logo") == "1":
            _delete_setting_file("logo")
            _set_setting("logo_filename", "")

        db.session.commit()
        flash("Configuración general guardada con éxito.", "success")
        return redirect(url_for("admin.cms_settings"))

    settings = get_site_settings()
    return render_template("admin/cms_settings.html", settings=settings)


def _set_setting(key: str, value: str) -> None:
    """Set a site-wide setting in the database."""
    row = PageContent.query.filter_by(page="settings", section=key).first()
    if row:
        row.content = value
    else:
        row = PageContent(page="settings", section=key, content=value)
        db.session.add(row)


def _delete_setting_file(setting_key: str) -> None:
    """Delete a file associated with a setting."""
    row = PageContent.query.filter_by(page="settings", section=setting_key).first()
    if not row or not row.content:
        return
    subdir = setting_key.replace("_filename", "")
    path = os.path.join(_uploads_path(subdir), row.content)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        logger.warning("Could not delete file: %s", path)


# ═══════════════════════════════════════════════════════════════════
# SEO Metadata
# ═══════════════════════════════════════════════════════════════════

@admin_bp.route("/cms/seo", methods=["GET", "POST"])
@admin_required
def cms_seo():
    """Edit SEO metadata for all pages."""
    if request.method == "POST":
        pages = ["index", "nosotros", "ministerios", "eventos", "contacto"]
        for page in pages:
            title = request.form.get(f"{page}_title", "").strip()
            description = request.form.get(f"{page}_description", "").strip()
            og_image = request.form.get(f"{page}_og_image", "").strip()

            if title:
                _set_seo_field(page, "title", title)
            if description:
                _set_seo_field(page, "description", description)
            if og_image:
                _set_seo_field(page, "og_image", og_image)

        db.session.commit()
        flash("SEO metadata actualizada con éxito.", "success")
        return redirect(url_for("admin.cms_seo"))

    meta = get_seo_metadata()
    return render_template("admin/cms_seo.html", meta=meta)


def _set_seo_field(page: str, field: str, value: str) -> None:
    """Set a single SEO field in the database."""
    key = f"{page}_{field}"
    row = PageContent.query.filter_by(page="seo", section=key).first()
    if row:
        row.content = value
    else:
        row = PageContent(page="seo", section=key, content=value)
        db.session.add(row)


# ── Admin navigation helper ───────────────────────────────────────

@admin_bp.context_processor
def admin_nav():
    return {
        "admin_sections": [
            {"name": "Dashboard", "endpoint": "admin.cms_dashboard", "icon": "home"},
            {"name": "Eventos", "endpoint": "admin.events", "icon": "calendar"},
            {"name": "Inicio (Hero)", "endpoint": "admin.cms_hero", "icon": "image"},
            {"name": "Nosotros", "endpoint": "admin.cms_nosotros", "icon": "users"},
            {"name": "Ministerios", "endpoint": "admin.cms_ministerios", "icon": "heart"},
            {"name": "Contacto", "endpoint": "admin.cms_contacto", "icon": "mail"},
            {"name": "Config. General", "endpoint": "admin.cms_settings", "icon": "settings"},
            {"name": "SEO", "endpoint": "admin.cms_seo", "icon": "seo"},
        ]
    }

