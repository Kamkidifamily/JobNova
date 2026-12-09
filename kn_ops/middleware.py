import traceback

from django.conf import settings
from django.shortcuts import render
from django.templatetags.static import static
from django.utils.html import escape

from .models import OpsEvent, OpsSettings

EXEMPT = ("/static/", "/media/", "/healthz", "/status/", "/accounts/", "/admin/", "/staff/", "/favicon")
QUIET = ("/healthz", "/static/", "/favicon", "/robots.txt")  # never touch the database for these
BANNER_CSS = "position:relative;z-index:60;padding:.65rem 3rem .65rem 1rem;text-align:center;font:600 .92rem/1.4 system-ui,'Segoe UI',sans-serif;"
COLORS = {"info": ("#e8f1fd", "#123e7a", "#9dbdf0"), "success": ("#e6f6ee", "#0f5132", "#9ad3b5"),
          "warning": ("#fff4d6", "#5c3d00", "#f0cf73")}


class OpsMiddleware:
    """Maintenance mode, announcement banner, admin shortcut, analytics consent, error capture."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(QUIET):
            return self.get_response(request)
        s = OpsSettings.get()
        user = getattr(request, "user", None)
        is_staff = bool(user and user.is_authenticated and user.is_staff)
        if s.maintenance and not is_staff and not request.path.startswith(EXEMPT):
            resp = render(request, "kn_ops/maintenance.html", {"s": s}, status=503)
            resp["Retry-After"] = "600"
            return resp
        response = self.get_response(request)
        try:
            self._inject(request, response, s, is_staff)
        except Exception:
            pass
        return response

    def _inject(self, request, response, s, is_staff):
        if request.path.startswith(("/admin/", "/static/", "/media/")) or response.status_code != 200:
            return
        if getattr(response, "streaming", False) or "text/html" not in response.get("Content-Type", ""):
            return
        if response.get("Content-Disposition"):
            return
        html = response.content.decode(response.charset or "utf-8", errors="replace")
        low = html.lower()
        if "<body" not in low or "</body>" not in low:
            return
        head, tail = "", ""
        if s.announcement:
            bg, fg, bd = COLORS.get(s.announcement_level, COLORS["info"])
            head = ('<div class="kn-announce" role="status" style="%sbackground:%s;color:%s;border-bottom:1px solid %s">%s'
                    '<button type="button" aria-label="Dismiss" onclick="this.parentNode.remove()" '
                    'style="position:absolute;right:.6rem;top:50%%;transform:translateY(-50%%);background:none;border:0;'
                    'color:inherit;font-size:1.2rem;cursor:pointer;padding:.2rem .5rem;min-height:0">&times;</button></div>'
                    % (BANNER_CSS, bg, fg, bd, escape(s.announcement)))
        if is_staff:
            dot = ('<span style="width:8px;height:8px;border-radius:50%;background:#ffb020;display:inline-block" '
                   'title="Maintenance is ON"></span>') if s.maintenance else ""
            tail += ('<a href="/staff/" class="kn-admin-pill" style="position:fixed;left:calc(1rem + env(safe-area-inset-left));'
                     'bottom:calc(1rem + env(safe-area-inset-bottom));z-index:1100;display:inline-flex;align-items:center;gap:.45rem;'
                     'padding:.55rem 1rem;border-radius:999px;background:#ff6b57;color:#1a0806;font:700 .85rem system-ui,sans-serif;'
                     'text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.25)">&#9881; Admin %s</a>' % dot)
            tail += '<script src="%s" defer></script>' % static("kazinova/admin-jobs.js")
        cid = getattr(settings, "CLARITY_ID", "")
        if cid:
            tail += '<script src="%s" data-clarity-id="%s" defer></script>' % (static("kazinova/consent.js"), escape(cid))
        if not head and not tail:
            return
        if head:
            i = low.index("<body")
            j = html.index(">", i) + 1
            html = html[:j] + head + html[j:]
            low = html.lower()
        if tail:
            k = low.rindex("</body>")
            html = html[:k] + tail + html[k:]
        response.content = html.encode(response.charset or "utf-8")
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(response.content))

    def process_exception(self, request, exception):
        from django.http import Http404
        if isinstance(exception, Http404):
            return None
        OpsEvent.record("error", "%s: %s" % (exception.__class__.__name__, exception), request,
                        detail="".join(traceback.format_exception(type(exception), exception, exception.__traceback__))[-20000:])
        return None
