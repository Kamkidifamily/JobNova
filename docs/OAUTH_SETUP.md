# Social sign-in setup

KaziNova uses `django-allauth` for Google, X, Apple and Facebook sign-in. Public users receive ordinary non-staff accounts; only a superuser can access Django administration.

1. In each provider's developer portal, create a web OAuth application.
2. Use the public HTTPS domain, not a local address, in production.
3. Add these callback URLs (replace `https://kazinova.example`):
   - Google: `https://kazinova.example/accounts/google/login/callback/`
   - X: `https://kazinova.example/accounts/twitter_oauth2/login/callback/`
   - Apple: `https://kazinova.example/accounts/apple/login/callback/`
   - Facebook: `https://kazinova.example/accounts/facebook/login/callback/`
4. Run `python manage.py createsuperuser`, sign in at `/admin/`, and open **Sites**. Change `example.com` to the production domain and note its ID.
5. Put that ID in `.env` as `SITE_ID`.
6. In **Social applications**, create one application per provider, paste its client ID/secret (Apple also needs its provider-specific key), and attach the production site.
7. Keep provider secrets out of source control. Test sign-in and account linking on the final HTTPS domain before launch.

Provider portals may require verified privacy-policy and terms URLs. Use provider documentation for current review requirements and Apple key formatting.
