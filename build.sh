#!/usr/bin/env bash
# Script de construccion para despliegue en Render (plan gratuito con SQLite)
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_demo
