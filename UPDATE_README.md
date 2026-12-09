# KaziNova 2.1.0 update

This package is a complete source tree based on `JobNova-current.zip`.

## Included fixes

- No Microsoft Clarity consent prompt and no Clarity script injection.
- Search filters now use current database values, preserve pagination, support source/work mode/employment type, and match any meaningful keyword.
- Job cleanup keeps plausible and non-English job titles, removes only high-confidence directory/navigation rows, runs outside web requests, and expires no-deadline listings after seven completed weekdays. Explicit deadlines take priority.
- Production signup once again requires email confirmation, with KaziNova confirmation templates and Brevo HTTPS delivery support.
- The source directory is seeded safely on every Render build without creating demo users or demo vacancies.
- Public `/health`, `/health/`, and legacy `/healthz` endpoints.
- Referee management and optional referee inclusion in generated CVs.
- Versioned saved CV/cover-letter copies in the Career library, with edit, download, and delete actions.
- More focused, ATS-friendly tailoring that ranks only the user's existing evidence and never invents claims.
- Developer/demo messages removed from public pages.

## Deploy

1. Back up the current repository and database.
2. Copy this package over the repository, preserving any local secrets in `.env`.
3. Review `docs/DEPLOY_UPDATE.md` and `docs/DOMAIN_AND_MONITOR_SETUP.md`.
4. Run:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_sources
.\.venv\Scripts\python.exe manage.py test
```

5. Commit and push. Render's build runs the migration and source seeding automatically.
6. In Render set `BREVO_API_KEY`, a Brevo-verified `DEFAULT_FROM_EMAIL`, `DJANGO_ALLOWED_HOSTS`, and `DJANGO_CSRF_TRUSTED_ORIGINS` before testing signup.

## Verification performed

- Python compile check
- Django system check
- migration drift check (`makemigrations --check --dry-run`)
- all 13 tests passed
- clean database migration and 15-source seed verified
- production setting check confirmed mandatory email verification
