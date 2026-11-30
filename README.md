# محله‌یار (MahaleYar / LocalBazaar)

بازار محله، نزدیک و قابل‌اعتماد.

A Django marketplace for neighborhood listings: register, post ads with photos and map coordinates, favorite listings, and report inappropriate content.

## Requirements

- Python 3.11+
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
| `DATABASE_PATH` | `db.sqlite3` | Optional absolute path to the SQLite file |
| `MEDIA_ROOT` | `media/` | Optional absolute path for uploaded files |

`.env`, `db.sqlite3`, `media/`, and `.venv/` are git-ignored.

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

## Production notes

- Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, and real `DJANGO_ALLOWED_HOSTS`.
- Serve with gunicorn, for example: `gunicorn config.wsgi:application`.
- Run `python manage.py collectstatic --noinput`; WhiteNoise serves compressed static files.
- Put media and the database on persistent storage and back them up.

## Project layout

```
config/      Django settings, URLs, WSGI/ASGI
accounts/    Custom user model, auth, profile
listings/    Listings, photos, favorites, reports
core/        Home page
templates/   Shared and app templates
static/      Design system CSS, fonts, SVG icons, JS, vendored Leaflet
media/       User uploads (not tracked)
```
