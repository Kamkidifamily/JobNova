# Production and privacy checklist

## Required before publishing

- Generate a unique secret: `python -c "import secrets; print(secrets.token_urlsafe(64))"`.
- Set `DJANGO_DEBUG=False`, the exact `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://...`, and `DJANGO_SECURE_SSL_REDIRECT=True`.
- Use managed PostgreSQL through `DATABASE_URL`; SQLite is only for local development.
- Use managed Redis through `REDIS_URL` for shared caching and cached database sessions.
- Configure SMTP so email verification and password recovery are delivered reliably.
- Configure Twilio only if SMS recovery is offered. Store credentials in deployment secrets, not `.env` in source control.
- Serve only over HTTPS behind a trusted proxy. Preserve `X-Forwarded-Proto`.
- Run `python manage.py check --deploy`, `python manage.py migrate`, and `python manage.py collectstatic --noinput` for each release.
- Back up the database and uploaded CV files, test restoration, and define retention/deletion rules. For multiple web instances, configure the `AWS_*` variables for shared private S3-compatible media storage.

## Capacity

Run `gunicorn kazinova.wsgi:application -c gunicorn.conf.py` behind a reverse proxy/load balancer. The app is stateless when PostgreSQL, Redis and shared object/media storage are external. Add workers or instances based on measured latency and database load rather than guesswork. Job sync should run in one scheduler/worker, not in every web process.

## Privacy controls included

KaziNova uses per-user foreign keys in every personal workflow, ownership checks in views, CSRF protection, HTTP-only same-site cookies, secure-cookie and HSTS settings in production, strong password validators, OAuth through established providers, non-enumerating SMS recovery messages, expiry/attempt limits, rate limiting, upload extension/size controls and an admin link visible only to staff.

A public launch still requires an organization-specific privacy notice, terms, incident process, dependency scanning, monitoring and an independent security review. Application data sent to an employer is then governed by that employer/source.
