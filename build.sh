#!/usr/bin/env bash
# Render build: install, collect static files, migrate, seed, create the owner account once
set -o errexit
pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_sources || true
python manage.py seed_jobsites || true
if [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --no-input || echo "Owner account already exists - skipped"
fi
python manage.py shell -c "from django.contrib.sites.models import Site; import os; h=os.environ.get('RENDER_EXTERNAL_HOSTNAME') or ''; d=(os.environ.get('DJANGO_ALLOWED_HOSTS','').split(',')[0].strip() or h); Site.objects.update_or_create(id=1, defaults={'domain': d, 'name': 'KaziNova'}) if d else None" || true
# --- KaziNova: fill jobs on every deploy (the live database starts empty) ---
echo "Fetching jobs..."
timeout 300 python manage.py sync_jobs || echo "sync_jobs skipped"
timeout 300 python manage.py scan_jobsites || echo "scan_jobsites skipped"
python manage.py kn_bridge_listings || echo 'bridge skipped'
python manage.py kn_clean_jobs || echo 'clean-up skipped'
