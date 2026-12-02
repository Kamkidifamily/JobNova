# KaziNova 2.0

**Discover. Tailor. Apply.** KaziNova is a Kenya-first Django job-search SaaS for public user registration, job discovery, honest requirement matching, application preparation and pipeline management.

## What changed in 2.0

- Public landing page plus self-service profiles; registered users get the complete workspace while Django administration remains staff-only.
- Google, X, Apple and Facebook sign-in through `django-allauth`.
- Email password recovery plus optional six-digit SMS recovery through Twilio.
- Career-library links for portfolios, GitHub, publications and other professional evidence.
- Four account-level themes: Ocean Sunset, Midnight Focus, Savanna Light and Orchid Studio.
- Skeleton loading states, clearer product writing and responsive UI improvements.
- Keyword search, continent filters and location dropdowns grouped by continent.
- Job posting and deadline dates on discovery/detail screens, with a closing-soon sort.
- Exact tracked redirects to each stored original application URL.
- Pagination and database indexes for larger job volumes.
- PostgreSQL/Redis configuration, WhiteNoise static assets, Gunicorn settings, secure production cookies/headers and upload limits.
- Public API synchronization every **two hours** through Windows Task Scheduler.

## New Windows installation

```powershell
cd C:\Users\ITIntern\Documents\Nova
py -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py check
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. The seeded demonstration login remains `demo` / `KaziNovaDemo!2026`; change or remove it before publishing.

## Update an existing installation safely

Extract this package to a temporary folder, not over the live folder, then run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
cd "$HOME\Downloads\KaziNova-MVP-v2.0.0"
.\scripts\update_existing_install.ps1 -TargetPath "C:\Users\ITIntern\Documents\Nova"
cd "C:\Users\ITIntern\Documents\Nova"
.\.venv\Scripts\Activate.ps1
python manage.py sync_jobs
# Run the next command in Administrator PowerShell:
.\scripts\install_scheduler.ps1
python manage.py runserver
```

The update script backs up `.env`, `db.sqlite3` and `media`, then preserves those items and `.venv` while copying the new code. It installs dependencies, applies migrations, collects static assets and runs checks.

## Every-two-hours job discovery

```powershell
python manage.py sync_jobs
# Administrator PowerShell:
.\scripts\install_scheduler.ps1
Get-ScheduledTask -TaskName "KaziNova Job Sync"
```

The API adapters cover Remote OK, Remotive and Arbeitnow. Link-only sources remain in the curated directory and are not scraped. This avoids bypassing logins or site controls. A source can provide a deadline only when its supported feed exposes one; otherwise KaziNova displays “Open until filled.”

## Account recovery

Email recovery works after SMTP variables in `.env` are configured. SMS recovery additionally needs `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`, and a saved profile phone in international format. Responses do not reveal whether an account exists; codes expire after 10 minutes and permit five attempts.

## Social sign-in and production

Read [docs/OAUTH_SETUP.md](docs/OAUTH_SETUP.md) and [docs/PRODUCTION.md](docs/PRODUCTION.md). For production use PostgreSQL and Redis, configure HTTPS and SMTP, create exactly the intended superuser(s), set `DJANGO_DEBUG=False`, and run `python manage.py check --deploy`.

## Quality checks

```powershell
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run
```
