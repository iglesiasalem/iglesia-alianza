"""WSGI entry point for Gunicorn (and `flask run`).

Usage (development):
    flask run

Usage (production):
    gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120
"""

from __future__ import annotations

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
