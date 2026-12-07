#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$HOME/mahaleyar}"
DATA_DIR="${DATA_DIR:-$HOME/mahaleyar-data}"
VENV_DIR="${VENV_DIR:-$HOME/.virtualenvs/mahaleyar}"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"
HOST="${PYTHONANYWHERE_HOST:-${USER}.pythonanywhere.com}"

echo "Project: $PROJECT_DIR"
echo "Persistent data: $DATA_DIR"
echo "Virtualenv: $VENV_DIR"
echo "Host: $HOST"

if [ ! -f "$PROJECT_DIR/manage.py" ]; then
    echo "ERROR: manage.py not found in $PROJECT_DIR"
    echo "Clone the repository first, or set PROJECT_DIR correctly."
    exit 1
fi

mkdir -p "$DATA_DIR/media"

if [ ! -d "$VENV_DIR" ]; then
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$PROJECT_DIR/requirements.txt"

cd "$PROJECT_DIR"

if [ ! -f .env ]; then
    SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
    cat > .env <<EOF
DJANGO_SECRET_KEY=$SECRET_KEY
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=$HOST
CSRF_TRUSTED_ORIGINS=https://$HOST
DJANGO_SECURE_SSL_REDIRECT=False
DATABASE_PATH=$DATA_DIR/db.sqlite3
MEDIA_ROOT=$DATA_DIR/media
EOF
    chmod 600 .env
    echo "Created .env with a generated secret (not printed)."
else
    echo ".env already exists; it was not changed."
fi

python manage.py migrate --noinput
python manage.py collectstatic --noinput

echo
echo "Setup complete. Next:"
echo "1. Create the web app in PythonAnywhere (Manual configuration, Python 3.12)."
echo "2. Set the virtualenv to: $VENV_DIR"
echo "3. Run: bash deploy/pythonanywhere_configure.sh"
echo "4. Add static mappings in the Web tab:"
echo "   /static/ -> $PROJECT_DIR/staticfiles/"
echo "   /media/  -> $DATA_DIR/media/"
echo "5. Turn on Force HTTPS, then Reload the web app."
echo "6. Create an admin account: source $VENV_DIR/bin/activate && cd $PROJECT_DIR && python manage.py createsuperuser"
