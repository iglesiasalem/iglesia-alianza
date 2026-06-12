"""WTForms for the contact page.

All fields have validators that reject empty/malformed input.
The honeypot field (website) traps bots without annoying users.
"""

from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional


class ContactForm(FlaskForm):
    """Contact form with standard fields and a honeypot."""

    nombre: StringField = StringField(
        "Nombre",
        validators=[DataRequired(message="Tu nombre es obligatorio."),
                    Length(max=100, message="Máximo 100 caracteres.")],
        render_kw={"placeholder": "Tu nombre", "class": "w-full rounded-lg border border-slate-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-600"},
    )

    email: StringField = StringField(
        "Correo electrónico",
        validators=[DataRequired(message="El correo es obligatorio."),
                    Email(message="Correo electrónico no válido."),
                    Length(max=120)],
        render_kw={"placeholder": "correo@ejemplo.com", "class": "w-full rounded-lg border border-slate-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-600", "type": "email"},
    )

    telefono: StringField = StringField(
        "Teléfono",
        validators=[Optional(), Length(max=20, message="Máximo 20 dígitos.")],
        render_kw={"placeholder": "+57 300 123 4567", "class": "w-full rounded-lg border border-slate-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-600", "type": "tel"},
    )

    mensaje: TextAreaField = TextAreaField(
        "Mensaje",
        validators=[DataRequired(message="El mensaje no puede estar vacío."),
                    Length(min=10, max=2000, message="Entre 10 y 2000 caracteres.")],
        render_kw={"placeholder": "Escribe tu mensaje aquí...", "class": "w-full rounded-lg border border-slate-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-600", "rows": "5"},
    )

    # honeypot — hidden from real users, bots fill it
    website: StringField = StringField(
        "Website",
        validators=[Optional()],
        render_kw={"style": "position:absolute;left:-9999px", "tabindex": "-1", "autocomplete": "off"},
    )
