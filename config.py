"""Application configuration with environment-based settings.

Uses python-dotenv to load .env in development. Production vars
are injected by Render via environment variables.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    """Immutable configuration container.

    All secrets are sourced exclusively from environment variables.
    Defaults are safe for local development only.
    """

    # Flask
    SECRET_KEY: str = os.getenv("SECRET_KEY", "aOuPsPwbjL_EEimqApqfLCkqXfdK9WIPm_6szkbrXTo")
    DEBUG: bool = os.getenv("FLASK_DEBUG", "1") == "1"
    TESTING: bool = False

    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "5000"))

    # Church data
    ORG_NAME: str = "Iglesia Cristiana La Alianza"
    ORG_FULL_NAME: str = "Alianza Cristiana y Misionera en Colombia"
    SEDE: str = "Dolores, Tolima, Colombia"
    PASTOR: str = os.getenv("PASTOR", "[EDITAR: Ps. Nombre Apellido]")
    DIRECCION: str = os.getenv("DIRECCION", "[EDITAR: Cra X #Y-ZZ, Dolores, Tolima]")
    WHATSAPP: str = os.getenv("WHATSAPP", "[EDITAR: +573001234567]")
    VERSE: str = (os.getenv("VERSE", "")
                  or "Mateo 28:19 — Por tanto, id, y haced discípulos a todas las naciones")
    HORARIOS: dict[str, list[str] | str] = field(default_factory=lambda: {
        "domingo": ["9:00 AM", "6:00 PM"],
        "miercoles": "7:00 PM",
    })
    SOCIALS: dict[str, str] = field(default_factory=lambda: {
        "facebook": os.getenv("FACEBOOK_URL", "https://facebook.com/iglesiaalianzadolores"),
        "youtube": os.getenv("YOUTUBE_URL", "https://youtube.com/@iglesiaalianzadolores"),
        "instagram": os.getenv("INSTAGRAM_URL", "https://instagram.com/iglesiaalianzadolores"),
    })

    # Email (SMTP) — optional; if unset, messages are logged
    SMTP_HOST: str | None = os.getenv("SMTP_HOST")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str | None = os.getenv("SMTP_USER")
    SMTP_PASS: str | None = os.getenv("SMTP_PASS")
    SMTP_TO: str | None = os.getenv("SMTP_TO")

    # Rate-limit
    RATE_LIMIT_MAX: int = int(os.getenv("RATE_LIMIT_MAX", "5"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # seconds

    # Database
    SQLALCHEMY_DATABASE_URI: str = os.getenv("DATABASE_URL", "sqlite:///church.db")

    # Admin
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "t2qaCYT7XFeF1RAl")

    # Base path
    BASE_DIR: Path = Path(__file__).resolve().parent

    # Uploads
    UPLOAD_FOLDER: str = str(BASE_DIR / "static" / "uploads")
    MAX_CONTENT_LENGTH: int = 16 * 1024 * 1024  # 16 MB


class DevelopmentConfig(Config):
    """Local dev overrides."""
    DEBUG: bool = True


class ProductionConfig(Config):
    """Production overrides — expects env vars to be set."""
    DEBUG: bool = False


class TestingConfig(Config):
    """Test overrides — disables CSRF, uses ephemeral data."""
    TESTING: bool = True
    SECRET_KEY: str = "test-secret"
    WTF_CSRF_ENABLED: bool = False


config_by_name: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config() -> Config:
    """Return the appropriate Config class based on FLASK_ENV."""
    env = os.getenv("FLASK_ENV", "development")
    cls = config_by_name.get(env, DevelopmentConfig)
    return cls()  # type: ignore[return-value]
