# Iglesia Cristiana La Alianza — Sede Dolores, Tolima

Sitio web oficial de la Iglesia Cristiana La Alianza, sede Dolores (Tolima, Colombia).

## Stack

| Capa       | Tecnología                          |
| ---------- | ----------------------------------- |
| Backend    | Python 3.12 + Flask 3.1             |
| Frontend   | Jinja2 + Tailwind CSS (CDN)         |
| Forms      | WTForms + Flask-WTF (CSRF)          |
| Server     | Gunicorn 23                         |
| Hosting    | Render (free tier)                  |

## Requisitos locales

- Python 3.12+
- pip

## Setup

```bash
git clone <repo-url>
cd iglesia-alianza

python -m venv .venv
.venv\Scripts\Activate      # Windows
source .venv/bin/activate   # Linux/macOS

pip install -r requirements.txt
cp .env.example .env        # editar con datos reales
```

## Ejecutar en desarrollo

```bash
flask run
# → http://localhost:5000
```

## Ejecutar tests

```bash
pytest tests/ -v
```

## Producción (Render)

1. Crear un nuevo **Web Service** en Render conectando el repo.
2. Render detecta automáticamente `render.yaml` o puedes configurar:
   - **Build Command:** *(vacío)*
   - **Start Command:** `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --access-logfile -`
3. Agregar variables de entorno (ver `.env.example`).
4. Render provee HTTPS, CDN global y deploy automático.

## Variables de Entorno

| Variable       | Obligatoria | Defecto                  | Descripción                          |
| -------------- | ----------- | ------------------------ | ------------------------------------ |
| `FLASK_ENV`    | No          | `development`            | `development`, `production`, `test`  |
| `SECRET_KEY`   | Sí (prod)   | `dev-secret-key-...`     | Clave secreta Flask (CSRF, sesiones) |
| `PASTOR`       | No          | `[EDITAR...]`            | Nombre del pastor titular            |
| `DIRECCION`    | No          | `[EDITAR...]`            | Dirección física de la sede          |
| `WHATSAPP`     | No          | `[EDITAR...]`            | Número de WhatsApp                   |
| `SMTP_HOST`    | No          | —                        | Servidor SMTP (opcional)             |
| `SMTP_USER`    | No          | —                        | Usuario SMTP                         |
| `SMTP_PASS`    | No          | —                        | Contraseña SMTP                      |
| `SMTP_TO`      | No          | —                        | Correo destino de los mensajes       |

Si no se configuran credenciales SMTP, los mensajes del formulario de contacto se loguean en stdout sin enviarse.

## Funcionalidades

- [x] Landing page con hero, horarios, contador regresivo al próximo servicio
- [x] Páginas: Nosotros, Ministerios, Eventos, Contacto
- [x] Formulario de contacto con validación WTForms y rate limiting por IP
- [x] Protección CSRF en todos los formularios
- [x] Schema.org JSON-LD (Church) para SEO
- [x] Open Graph tags dinámicas por ruta
- [x] WhatsApp FAB con animación pulse
- [x] Mapas embebidos con lazy loading
- [x] Diseño responsive mobile-first con Tailwind
- [x] Tema accesible WCAG 2.2 AA (skip link, focus-visible, ARIA labels)
- [x] Páginas de error 404 y 500
- [x] sitemap.xml + robots.txt
- [x] Tests unitarios con pytest

## Estructura

```
iglesia-alianza/
  app/
    __init__.py     # Flask factory (create_app)
    routes.py       # Blueprints: main + contact
    forms.py        # WTForms para contacto
    utils.py        # Helpers (email, next event)
  templates/
    base.html       # Layout con SEO, OG, JSON-LD, Tailwind
    components/     # navbar, footer, hero, whatsapp-fab
    pages/          # index, nosotros, ministerios, eventos, contacto, 404, 500
  static/
    css/input.css   # Animaciones + overrides
    js/main.js      # Countdown, IntersectionObserver, mobile menu
    sitemap.xml
    robots.txt
  tests/
    test_routes.py  # Pytest: 200s, form validation, rate limit
  config.py         # Config por entorno
  wsgi.py           # Entry point Gunicorn
  requirements.txt  # Dependencias pineadas
  render.yaml       # Deploy config
  .env.example      # Template de variables
```

## Performance

- First Paint estimado: <1.2s (Tailwind CDN cacheado globalmente)
- TTI estimado: <2.0s (JS mínimo, lazy en iframes y scripts)
- Lighthouse target: 100 en todas las categorías

## Fallbacks

- **SMTP no configurado:** Los mensajes se loguean en vez de enviarse.
- **Google Maps offline:** Muestra placeholder gris.
- **Fuentes no cargan:** fallback a system-ui / sans-serif.
- **IntersectionObserver no soportado:** fade-in no se aplica (no es crítico).
