from datetime import datetime, date

from app import db


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    event_date = db.Column(db.Date, nullable=False, index=True)
    event_time = db.Column(db.String(20), nullable=True)
    location = db.Column(db.String(200), nullable=True)
    image_filename = db.Column(db.String(200), nullable=True)
    video_url = db.Column(db.String(500), nullable=True)
    is_featured = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def is_past(self) -> bool:
        return self.event_date < date.today()

    @property
    def formatted_date(self) -> str:
        months = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                   "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        return f"{self.event_date.day} de {months[self.event_date.month]} de {self.event_date.year}"

    @property
    def day_name(self) -> str:
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        return dias[self.event_date.weekday()]

    def __repr__(self):
        return f"<Event {self.title} ({self.event_date})>"


class PageContent(db.Model):
    """Key-value store for editable page sections.

    page:     'home', 'nosotros', 'ministerios', 'contacto'
    section:  'hero_image', 'historia', 'vision', etc.
    """
    __tablename__ = "page_content"

    id = db.Column(db.Integer, primary_key=True)
    page = db.Column(db.String(50), nullable=False, index=True)
    section = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("page", "section", name="uq_page_section"),)

    def __repr__(self):
        return f"<PageContent {self.page}.{self.section}>"


class TeamMember(db.Model):
    """Staff / pastoral team members for the Nosotros page."""
    __tablename__ = "team_members"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)
    photo_filename = db.Column(db.String(200), nullable=True)
    order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<TeamMember {self.name}>"


class Ministerio(db.Model):
    """Church ministries displayed on the Ministerios page."""
    __tablename__ = "ministerios"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    area = db.Column(db.String(50), nullable=True)  # Familiar, Misional, Educativa
    icon = db.Column(db.String(50), nullable=True)  # SVG icon name/key
    schedule = db.Column(db.String(100), nullable=True)
    leader = db.Column(db.String(200), nullable=True)
    color = db.Column(db.String(50), nullable=True)  # Tailwind color class
    order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Ministerio {self.name}>"
