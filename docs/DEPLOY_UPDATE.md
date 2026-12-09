# KaziNova deployment update

## Required Render environment variables

- `DJANGO_ALLOWED_HOSTS`: include `kazinova.onrender.com` and every custom hostname, comma-separated.
- `DJANGO_CSRF_TRUSTED_ORIGINS`: include each custom HTTPS origin, comma-separated, for example `https://kazinova.is-a.dev`.
- `BREVO_API_KEY`: Brevo API key for email delivery over HTTPS.
- `DEFAULT_FROM_EMAIL`: a sender verified in Brevo, for example `KaziNova <hello@your-domain.example>`.

The build runs migrations, seeds the source directory, syncs public API listings, bridges scanner listings and cleans expired jobs. The public monitor endpoint is `/health`; `/healthz` remains as a compatibility alias. `/health?deep=1` also tests the database but should not be used for frequent free-plan monitoring.

Microsoft Clarity is not loaded by this release and no analytics-accept prompt is shown. This avoids tracking visitors without an explicit account-level opt-in.
