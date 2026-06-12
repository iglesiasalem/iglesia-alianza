"""Seed the database with initial content for the church website.

Run once after creating the database tables:
    flask shell
    >>> from app.seed_data import seed_all
    >>> seed_all()
"""

from __future__ import annotations

from datetime import datetime, date

from app import db
from app.models import PageContent, TeamMember, Ministerio


def seed_page_content() -> None:
    """Seed default page content if not already present."""
    defaults = [
        ("home", "hero_image", "https://images.unsplash.com/photo-1438032005730-c779502df39b?w=1920&q=80"),
        ("nosotros", "historia", """<div class="bg-slate-50 rounded-2xl p-8 border border-slate-100">
  <h3 class="font-semibold text-lg text-church-dark mb-3">Origen Mundial</h3>
  <p>La <strong>Alianza Cristiana y Misionera</strong> fue fundada en <strong>1887</strong> por <strong>Albert Benjamin Simpson</strong>, un ministro presbiteriano, en <strong>Old Orchard Beach, Maine, Estados Unidos</strong>. Su propósito original fue llevar el evangelio a las masas desposeídas, proclamando a Cristo como Salvador, Santificador, Sanador y Rey que viene: el <strong>Evangelio Cuádruple</strong>.</p>
</div>
<div class="bg-slate-50 rounded-2xl p-8 border border-slate-100">
  <h3 class="font-semibold text-lg text-church-dark mb-3">Llegada a Colombia</h3>
  <p>La Alianza llegó a Colombia en <strong>1924</strong> a través de <strong>Ipiales, Nariño</strong>. Ese mismo año se registraron los primeros creyentes colombianos.</p>
</div>
<div class="bg-slate-50 rounded-2xl p-8 border border-slate-100">
  <h3 class="font-semibold text-lg text-church-dark mb-3">Persecución Inicial (1920s)</h3>
  <p>Los primeros años fueron de fuerte persecución católica. Gritaban: <em>"¡Fuera los Protestantes! ¡Abajo los masones!"</em>.</p>
</div>
<div class="bg-slate-50 rounded-2xl p-8 border border-slate-100">
  <h3 class="font-semibold text-lg text-church-dark mb-3">Extensión al Tolima (1930s)</h3>
  <p>En la <strong>década de 1930</strong>, la Alianza se extendió desde Nariño hacia el <strong>Tolima</strong>.</p>
</div>
<div class="bg-slate-50 rounded-2xl p-8 border border-slate-100">
  <h3 class="font-semibold text-lg text-church-dark mb-3">Crecimiento Actual</h3>
  <p>Hoy la Alianza Cristiana y Misionera está presente en <strong>más de 80 países</strong>, cuenta con <strong>más de 6 millones de miembros</strong> y <strong>22,000 congregaciones</strong> alrededor del mundo.</p>
</div>"""),
        ("nosotros", "vision", "Ser una Iglesia llena de amor, sensible a la necesidad de las personas, ayudándolas a alcanzar el carácter de Cristo, en nuestra región."),
        ("nosotros", "mision", "GUIAR a toda persona a conocer el amor de Cristo, SUPLIENDO sus necesidades y CREANDO un ambiente de comunión para desarrollar una vida nueva."),
        ("nosotros", "creencias", """<div class="grid grid-cols-1 md:grid-cols-3 gap-6">
  <div class="bg-white rounded-2xl p-6 shadow-sm border border-slate-100">
    <h3 class="font-semibold text-lg text-church-dark mb-2">La Biblia</h3>
    <p class="text-slate-600 text-sm leading-relaxed">Creemos que la Biblia es la Palabra inspirada de Dios, infalible y suficiente para nuestra fe y conducta.</p>
  </div>
  <div class="bg-white rounded-2xl p-6 shadow-sm border border-slate-100">
    <h3 class="font-semibold text-lg text-church-dark mb-2">La Trinidad</h3>
    <p class="text-slate-600 text-sm leading-relaxed">Creemos en un solo Dios eterno manifestado en tres personas: Padre, Hijo y Espíritu Santo.</p>
  </div>
  <div class="bg-white rounded-2xl p-6 shadow-sm border border-slate-100">
    <h3 class="font-semibold text-lg text-church-dark mb-2">La Salvación</h3>
    <p class="text-slate-600 text-sm leading-relaxed">Creemos que la salvación es por gracia mediante la fe en Jesucristo, quien murió y resucitó por nuestros pecados.</p>
  </div>
</div>"""),
        ("contacto", "info_adicional", ""),
        ("contacto", "map_url", "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d127348.78957560727!2d-74.5833!3d3.5333!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x8e3f0b8a1b1b1b1b%3A0x1b1b1b1b1b1b1b1b!2sDolores%2C%20Tolima!5e0!3m2!1ses!2sco!4v1"),
    ]

    for page, section, content in defaults:
        existing = PageContent.query.filter_by(page=page, section=section).first()
        if not existing:
            row = PageContent(page=page, section=section, content=content)
            db.session.add(row)

    db.session.commit()


def seed_ministerios() -> None:
    """Seed default ministries if not already present."""
    if Ministerio.query.count() > 0:
        return

    ministerios = [
        Ministerio(name="Ministerio Infantil", description="Discipular y evangelizar a los pequeños, creando compasión por los no alcanzados.",
                    area="Familiar", color="bg-pink-500", order=1, is_active=True),
        Ministerio(name="Ministerio de Jóvenes", description="Jóvenes avivados por el Espíritu Santo para cumplir la Gran Comisión.",
                    area="Familiar", color="bg-church-gold", order=2, is_active=True),
        Ministerio(name="Ministerio de Discipulado", description="Discipulado integral para restaurar y fortalecer al hombre en lo personal.",
                    area="Familiar", color="bg-church-blue", order=3, is_active=True),
        Ministerio(name="Ministerio de Mujeres", description="Aportar herramientas para el desarrollo práctico del llamado de la mujer aliancista.",
                    area="Familiar", color="bg-pink-500", order=4, is_active=True),
        Ministerio(name="Misiones Alianza", description="Fomentar, avivar y reforzar la cultura misionera en cada sede.",
                    area="Misional", color="bg-emerald-500", order=5, is_active=True),
        Ministerio(name="Plantación de Iglesias", description="Sensibilizar y capacitar iglesias para la plantación de iglesias saludables.",
                    area="Misional", color="bg-blue-500", order=6, is_active=True),
        Ministerio(name="Bienestar Pastoral", description='Velar por el bienestar del cuerpo pastoral y su familia. "Pastor saludable, familia saludable, iglesia saludable".',
                    area="Misional", color="bg-teal-500", order=7, is_active=True),
        Ministerio(name="Educación Cristiana", description="Capacitar la iglesia en educación cristiana y servicio a Dios.",
                    area="Educativa", color="bg-purple-500", order=8, is_active=True),
        Ministerio(name="Oración Continua", description="Movimiento nacional de oración continua por el quehacer misional.",
                    area="Educativa", color="bg-indigo-500", order=9, is_active=True),
    ]

    for m in ministerios:
        db.session.add(m)
    db.session.commit()


def seed_settings() -> None:
    """Seed default site-wide settings if not already present."""
    defaults = [
        ("settings", "org_name", "Iglesia Cristiana La Alianza"),
        ("settings", "org_full_name", "Alianza Cristiana y Misionera en Colombia"),
        ("settings", "sede", "Dolores, Tolima, Colombia"),
        ("settings", "pastor", "[EDITAR: Ps. Nombre Apellido]"),
        ("settings", "direccion", "[EDITAR: Calle Principal #X-XX]"),
        ("settings", "whatsapp", "[EDITAR: +573001234567]"),
        ("settings", "facebook_url", "#"),
        ("settings", "youtube_url", "#"),
        ("settings", "instagram_url", "#"),
        ("settings", "verse_text", "Por tanto, id, y haced discípulos a todas las naciones, bautizándolos en el nombre del Padre, y del Hijo, y del Espíritu Santo"),
        ("settings", "verse_ref", "Mateo 28:19"),
        ("settings", "horario_sabado", "6:00 PM — 9:00 PM"),
        ("settings", "horario_domingo", "9:30 AM — 12:00 PM"),
        ("settings", "horario_miercoles", "7:00 PM — Estudio EFI"),
        ("settings", "logo_filename", ""),
        ("settings", "hero_title", ""),
        ("settings", "hero_subtitle", ""),
    ]

    for page, section, content in defaults:
        existing = PageContent.query.filter_by(page=page, section=section).first()
        if not existing:
            row = PageContent(page=page, section=section, content=content)
            db.session.add(row)

    db.session.commit()


def seed_seo() -> None:
    """Seed default SEO metadata if not already present."""
    defaults = [
        ("seo", "index_title", "Iglesia Cristiana La Alianza — Sede Dolores, Tolima"),
        ("seo", "index_description", "Somos una comunidad de fe comprometida con llevar el mensaje de esperanza y amor de Cristo a Dolores, Tolima y toda Colombia."),
        ("seo", "index_og_image", "/static/img/og-default.jpg"),
        ("seo", "nosotros_title", "Quiénes Somos — Iglesia Cristiana La Alianza"),
        ("seo", "nosotros_description", "Conoce nuestra historia, visión, misión y el equipo pastoral de la Iglesia Cristiana La Alianza en Dolores, Tolima."),
        ("seo", "nosotros_og_image", "/static/img/og-default.jpg"),
        ("seo", "ministerios_title", "Ministerios — Iglesia Cristiana La Alianza"),
        ("seo", "ministerios_description", "Descubre nuestros ministerios: Alabanza, Juventud, Escuela Dominical, Mujeres y Más. Hay un lugar para ti."),
        ("seo", "ministerios_og_image", "/static/img/og-default.jpg"),
        ("seo", "eventos_title", "Eventos — Iglesia Cristiana La Alianza"),
        ("seo", "eventos_description", "Calendario de eventos, reuniones y actividades especiales de la Iglesia Cristiana La Alianza en Dolores, Tolima."),
        ("seo", "eventos_og_image", "/static/img/og-default.jpg"),
        ("seo", "contacto_title", "Contacto — Iglesia Cristiana La Alianza"),
        ("seo", "contacto_description", "Ponte en contacto con nosotros. Estamos ubicados en Dolores, Tolima. Te esperamos con los brazos abiertos."),
        ("seo", "contacto_og_image", "/static/img/og-default.jpg"),
    ]

    for page, section, content in defaults:
        existing = PageContent.query.filter_by(page=page, section=section).first()
        if not existing:
            row = PageContent(page=page, section=section, content=content)
            db.session.add(row)

    db.session.commit()


def seed_all() -> None:
    """Run all seeders."""
    seed_page_content()
    seed_ministerios()
    seed_settings()
    seed_seo()
    print("[OK] Datos iniciales sembrados correctamente.")
