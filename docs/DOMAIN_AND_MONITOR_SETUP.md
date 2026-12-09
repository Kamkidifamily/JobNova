# KaziNova monitor and free-domain setup

## Health endpoint

This release exposes all three compatibility URLs:

- `https://kazinova.onrender.com/health`
- `https://kazinova.onrender.com/health/`
- `https://kazinova.onrender.com/healthz`

Use `/health` for Render and external uptime checks. It returns HTTP 200 and JSON without touching the database. Use `/health?deep=1` only for occasional database diagnostics.

## UptimeRobot settings

Create a **Keyword monitor** with:

- Friendly name: `KaziNova health`
- URL: `https://kazinova.onrender.com/health`
- Method: `GET`
- Keyword: `"status": "ok"`
- Alert condition: keyword **not found**
- Interval: `5 minutes` (the free-plan interval)
- Response timeout: `90 seconds`, if the control is available
- SSL/TLS errors: alert
- Alert contacts: the administrator's email

A five-minute monitor sends inbound requests often enough to avoid Render's 15-minute idle window while it remains enabled. This consumes almost all of one always-running free service's monthly instance allowance, so check Render's monthly usage and do not keep other free web services permanently warm in the same workspace.

## is-a.dev option

Use this only if KaziNova meets is-a.dev's current eligibility rules, including its non-commercial-site requirement.

1. In Render, open the `kazinova` web service, then **Settings > Custom Domains > Add Custom Domain**. Enter `kazinova.is-a.dev` (or another available label) and save.
2. Fork `https://github.com/is-a-dev/register`.
3. In the fork, create `domains/kazinova.json`:

```json
{
  "owner": {
    "username": "YOUR_GITHUB_USERNAME"
  },
  "records": {
    "CNAME": "kazinova.onrender.com"
  },
  "proxied": false
}
```

4. Commit the file, open a pull request to the upstream repository, keep the pull-request template, and include the requested live preview link and screenshot.
5. After maintainers merge it and DNS resolves, return to Render's Custom Domains section and click **Verify**.
6. In Render environment variables set:
   - `DJANGO_ALLOWED_HOSTS=kazinova.onrender.com,kazinova.is-a.dev`
   - `DJANGO_CSRF_TRUSTED_ORIGINS=https://kazinova.is-a.dev`
7. Redeploy. Render issues and renews TLS automatically and redirects HTTP to HTTPS.

## DigitalPlat option

DigitalPlat delegates the registered name to an external authoritative DNS service; it does not provide the ordinary DNS-record editor.

1. Create the complete intended zone at an external DNS provider that supports delegated zones and copy every assigned authoritative nameserver hostname.
2. Sign in to `https://dash.domain.digitalplat.org/`, read current notices, and choose **Register**.
3. Enter the label, select an available suffix such as `.dpdns.org`, check availability, and review any displayed slot, price, limit, and policy requirements.
4. Enter every external nameserver hostname, registrant details, and policy acknowledgement; then submit.
5. In **Domain List**, wait until the exact domain is active and record its expiration/renewal date.
6. Add the exact domain to Render under **Settings > Custom Domains**.
7. In the external DNS zone, add the record Render requests. With Cloudflare, use a DNS-only CNAME at `@` to `kazinova.onrender.com` if CNAME flattening is available. With another provider, use its ALIAS/ANAME support or the A record value Render displays. Remove conflicting AAAA records.
8. Return to Render and click **Verify**.
9. Add the domain to `DJANGO_ALLOWED_HOSTS`, add its full HTTPS origin to `DJANGO_CSRF_TRUSTED_ORIGINS`, and redeploy.
10. Test the custom domain over HTTPS, sign-up confirmation, sign-in, and a CSRF-protected form submission.

## Which visitors see cold-start behavior?

KaziNova's pages are Django templates served by the same Render web service as its endpoints. Therefore, a visitor opening `/`, `/app/`, `/jobs/`, `/health`, or a custom domain can trigger the same cold start. The waiting/loading page is not limited to people opening an API URL. A separate static frontend would load its shell independently, but requests to a sleeping backend would still wait.
