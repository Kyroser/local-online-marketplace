#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$HOME/mahaleyar}"
VENV_DIR="${VENV_DIR:-$HOME/.virtualenvs/mahaleyar}"

cd "$PROJECT_DIR"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

git pull --ff-only
python -m pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py collectstatic --noinput

echo "Update complete. Click Reload in the PythonAnywhere Web tab."
