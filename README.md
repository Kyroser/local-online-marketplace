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

## Deploy on PythonAnywhere (free, persistent SQLite and media)

The deployment target is PythonAnywhere's **Beginner** plan. It is not serverless,
but it is the option that keeps SQLite and uploaded media on a persistent disk
without a credit card or a paid plan.

Official references:

- Pricing and Beginner limits: https://www.pythonanywhere.com/pricing/
- Supported Python versions (3.12 is available): https://help.pythonanywhere.com/pages/PythonVersions
- Django deployment: https://help.pythonanywhere.com/pages/DeployExistingDjangoProject
- Static/media mappings: https://help.pythonanywhere.com/pages/DjangoStaticFiles
- Free accounts: 512 MiB disk, one web app, one worker, low bandwidth,
  restricted outbound HTTP(S), free HTTPS on `*.pythonanywhere.com`.
  No custom domain on the free plan.

### One-time setup

1. Create a PythonAnywhere account and choose the **Beginner (free)** plan.
2. Open a **Bash console** and clone the repository:

```bash
git clone https://github.com/Kyroser/local-online-marketplace.git ~/mahaleyar
cd ~/mahaleyar
git checkout main
```

3. Run the setup script:

```bash
bash deploy/pythonanywhere_setup.sh
```

This creates the virtualenv, installs requirements, creates a private `.env`
with a generated secret, creates persistent data directories, runs migrations,
and collects static files. It uses:

```text
Data:  /home/<username>/mahaleyar-data/
DB:    /home/<username>/mahaleyar-data/db.sqlite3
Media: /home/<username>/mahaleyar-data/media/
Static:/home/<username>/mahaleyar/staticfiles/
```

4. In the **Web** tab, click **Add a new web app**, choose **Manual configuration**,
   then choose **Python 3.12**.
5. In **Code**, set both **Source code** and **Working directory** to
   `/home/<username>/mahaleyar`.
6. In **Virtualenv**, enter `/home/<username>/.virtualenvs/mahaleyar`.
7. Run the WSGI configuration helper:

```bash
bash deploy/pythonanywhere_configure.sh
```

8. In **Static Files**, add:

| URL | Path |
| --- | --- |
| `/static/` | `/home/<username>/mahaleyar/staticfiles/` |
| `/media/` | `/home/<username>/mahaleyar-data/media/` |

9. In **Security**, turn on **Force HTTPS**.
10. Click **Reload**.
11. Create the admin account:

```bash
source /home/<username>/.virtualenvs/mahaleyar/bin/activate
cd /home/<username>/mahaleyar
python manage.py createsuperuser
```

The public URL will be:

```text
https://<username>.pythonanywhere.com/
```

Admin: `https://<username>.pythonanywhere.com/admin/`

Keep **one web worker** on the free plan. Multiple processes must not write to
the same SQLite file concurrently.

### Move existing local data

Do this only after the fresh deployment is working, and keep the local backups
outside the repository.

- Upload `db.sqlite3` to `/home/<username>/mahaleyar-data/`.
- Upload the media files to `/home/<username>/mahaleyar-data/media/`
  (or upload `media.tar.gz` and extract it there).
- Reload the web app.

Do not delete the local `db.sqlite3` or `media/` directory until the server copy
has been verified.

### Updates

```bash
cd ~/mahaleyar
bash deploy/update.sh
```

Then click **Reload** in the Web tab. The database and media are outside the
repository and are not touched by `git pull`.

### Backups

```bash
bash deploy/backup.sh
```

The script creates a consistent SQLite backup and a media archive in
`~/mahaleyar-backups`, keeps 14 days, and prints the paths. Download them from
the **Files** tab; a copy on the same host is not sufficient as an off-site backup.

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
