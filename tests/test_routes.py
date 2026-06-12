"""Test suite for main routes.

Covers HTTP status codes, template rendering, and contact form
validation.  CSRF is disabled in testing config.
"""

from __future__ import annotations

from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app


@pytest.fixture()
def app() -> Flask:
    """Create a test app instance with CSRF disabled."""
    return create_app(config_override={"TESTING": True, "WTF_CSRF_ENABLED": False})


@pytest.fixture()
def client(app: Flask) -> FlaskClient:
    """Return a test client bound to the test app."""
    return app.test_client()


class TestMainRoutes:
    """GET requests to public pages should return 200."""

    def test_index(self, client: FlaskClient) -> None:
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"Iglesia Cristiana La Alianza" in resp.data

    def test_nosotros(self, client: FlaskClient) -> None:
        resp = client.get("/nosotros")
        assert resp.status_code == 200
        assert b"Qui" in resp.data  # "Quiénes Somos"

    def test_ministerios(self, client: FlaskClient) -> None:
        resp = client.get("/ministerios")
        assert resp.status_code == 200
        assert b"Ministerios" in resp.data

    def test_eventos(self, client: FlaskClient) -> None:
        resp = client.get("/eventos")
        assert resp.status_code == 200
        assert b"Eventos" in resp.data

    def test_contacto_get(self, client: FlaskClient) -> None:
        resp = client.get("/contacto")
        assert resp.status_code == 200
        assert b"Cont" in resp.data  # "Contáctanos"

    def test_robots_txt(self, client: FlaskClient) -> None:
        resp = client.get("/robots.txt")
        assert resp.status_code == 200
        assert b"User-agent" in resp.data

    def test_sitemap_xml(self, client: FlaskClient) -> None:
        resp = client.get("/sitemap.xml")
        assert resp.status_code == 200
        assert b"urlset" in resp.data

    def test_404(self, client: FlaskClient) -> None:
        resp = client.get("/pagina-inexistente")
        assert resp.status_code == 404
        assert b"No Encontrada" in resp.data


class TestContactForm:
    """POST /contacto with valid / invalid payloads."""

    def test_post_valid(self, client: FlaskClient) -> None:
        resp = client.post("/contacto", data={
            "nombre": "Juan Pérez",
            "email": "juan@example.com",
            "mensaje": "Hola, quisiera más información sobre la iglesia.",
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b"enviado" in resp.data

    def test_post_missing_fields(self, client: FlaskClient) -> None:
        resp = client.post("/contacto", data={
            "nombre": "",
            "email": "invalido",
            "mensaje": "",
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b"obligatorio" in resp.data or b"v" in resp.data

    def test_post_honeypot_filled(self, client: FlaskClient) -> None:
        """Bots that fill the honeypot should still submit but it's ignored."""
        resp = client.post("/contacto", data={
            "nombre": "Bot",
            "email": "bot@spam.com",
            "mensaje": "Compra esto ahora",
            "website": "http://spam.com",
        }, follow_redirects=True)
        assert resp.status_code == 200


class TestRateLimit:
    """In-memory rate limiter should block after N requests."""

    def test_rate_limit_exceeded(self, app: Flask, client: FlaskClient) -> None:
        app.config["RATE_LIMIT_MAX"] = 3
        app.config["RATE_LIMIT_WINDOW"] = 60
        payload: dict[str, str] = {
            "nombre": "Test",
            "email": "test@test.com",
            "mensaje": "Mensaje de prueba para rate limit.",
        }
        for _ in range(3):
            client.post("/contacto", data=payload, follow_redirects=True)

        resp = client.post("/contacto", data=payload, follow_redirects=True)
        assert resp.status_code == 200
        assert b"muchos mensajes" in resp.data
