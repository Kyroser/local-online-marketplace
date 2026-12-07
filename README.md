# محله‌یار (MahaleYar / LocalBazaar)

بازار محله، نزدیک و قابل‌اعتماد.

A Django marketplace for neighborhood listings: register, post ads with photos and map coordinates, favorite listings, and report inappropriate content.

## Requirements

- Python 3.12
- pip

## Local setup

```bash
git clone <repo-url>
cd localbazaar

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# edit .env and set DJANGO_SECRET_KEY

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ .

## Environment variables

Loaded from `.env` in the project root (existing environment variables take precedence).

| Variable | Default | Notes |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | insecure dev key | Required in production |
| `DJANGO_DEBUG` | `True` | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated; required in production |
| `CSRF_TRUSTED_ORIGINS` | empty | Comma-separated full origins, e.g. `https://user.pythonanywhere.com` |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` | Set `False` on PythonAnywhere and use its Force HTTPS switch |
| `DATABASE_PATH` | `db.sqlite3` | Absolute path to the SQLite file |
| `MEDIA_ROOT` | `media/` | Absolute path for uploaded files |

`.env`, `db.sqlite3`, `media/`, and `.venv/` are git-ignored. Production keeps the
database and media outside the source checkout so deployments cannot erase them.

Health check: `GET /healthz/` returns `200` only when the database is reachable.

## Design system

- `static/css/tokens.css` defines the brand palette, semantic colors, spacing, type scale, radii, shadows, motion, and layout tokens.
- `static/css/app.css` contains shared layout and components: header, navigation, footer, buttons, forms, messages, badges, pagination, and empty states.
- `static/css/pages.css` contains page-level composition while pages are migrated to the shared components.
- Vazirmatn is self-hosted from `static/fonts/vazirmatn/` under the SIL Open Font License; no external font request is made.
- Interface icons come from `static/icons/sprite.svg`; branding uses the local SVG mark and favicon.

## Tests

```bash
python manage.py test
```

## Project layout

```
config/      Django settings, URLs, WSGI/ASGI
accounts/    Custom user model, auth, profile
listings/    Listings, photos, favorites, reports
core/        Home page
templates/   Shared and app templates
static/      Design system CSS, fonts, SVG icons, JS, vendored Leaflet
deploy/      PythonAnywhere WSGI/setup/update/backup scripts
media/       User uploads (not tracked)
```
