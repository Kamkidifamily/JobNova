"""Fetches a job board / careers page and extracts links to individual job adverts."""
import ipaddress
import re
import socket
from datetime import timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import requests
from django.utils import timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 KaziNovaBot/1.0")
MAX_BYTES = 3_000_000
MAX_LINKS = 80

JOB_WORDS = re.compile(
    r"(job|vacanc|career|position|role|officer|manager|engineer|developer|assistant|analyst|"
    r"intern|consultant|specialist|coordinator|accountant|driver|nurse|teacher|technician|director|"
    r"lead|executive|associate|clerk|administrator|supervisor|advisor|adviser|designer|scientist|"
    r"lecturer|tutor|cashier|sales|marketing|support|agent|head of|chief|graduate|trainee|attachment)", re.I)
PATH_HINT = re.compile(r"/(job|jobs|vacanc|career|position|listing|opening|advert|opportunit|posting)", re.I)
SKIP_HREF = re.compile(r"^\s*(mailto:|tel:|javascript:|#)", re.I)
SKIP_PATH = re.compile(r"(login|signin|sign-in|sign_in|register|signup|sign-up|privacy|terms|cookie|"
                       r"/about|/contact|/faq|/help|/blog|/news|/tag/|/category/|/author/|/employer|"
                       r"/pricing|/post-a-job|/post-job|/advertise|/cv|/resume|share)", re.I)
SKIP_TEXT = re.compile(r"(^\s*(all |browse|view all|see all|more|next|previous|prev|page \d|home|read more|apply now)\b)|"
                       r"(\bjobs?\s*$)|(^\s*jobs?\s+(in|by|at|for)\b)|(\(\d+\)\s*$)|(^\d+\s*$)", re.I)


class UnsafeURL(ValueError):
    pass


def check_url(url):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise UnsafeURL("Use a full link starting with http:// or https://")
    port = p.port or (443 if p.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(p.hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise UnsafeURL("That website could not be found.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise UnsafeURL("Private or local network addresses are not allowed.")


def fetch(url):
    for _ in range(6):
        check_url(url)
        r = requests.get(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml",
                                       "Accept-Language": "en-GB,en;q=0.9"},
                         timeout=15, allow_redirects=False, stream=True)
        if r.status_code in (301, 302, 303, 307, 308):
            url = urljoin(url, r.headers.get("Location", ""))
            r.close()
            continue
        r.raise_for_status()
        ctype = r.headers.get("Content-Type", "").lower()
        if ctype and "html" not in ctype:
            r.close()
            raise ValueError("That link is not a web page.")
        data = b""
        for chunk in r.iter_content(65536):
            data += chunk
            if len(data) > MAX_BYTES:
                break
        r.close()
        enc = r.encoding if "charset" in ctype else "utf-8"
        return url, data.decode(enc or "utf-8", errors="replace")
    raise ValueError("Too many redirects.")


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self._href, self._text, self._title, self._skip = [], None, [], "", 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        if tag == "a":
            a = dict(attrs)
            self._href = a.get("href")
            self._title = a.get("title") or a.get("aria-label") or ""
            self._text = []

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1
        if tag == "a" and self._href is not None:
            text = " ".join(" ".join(self._text).split()) or " ".join(self._title.split())
            self.links.append((self._href, text))
            self._href = None

    def handle_data(self, d):
        if self._href is not None and not self._skip:
            self._text.append(d)


def _root(host):
    host = (host or "").lower()
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "go", "or", "ac", "com", "org", "ne", "gov", "net"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def extract(base_url, html):
    parser = _Links()
    try:
        parser.feed(html)
    except Exception:
        pass
    root = _root(urlparse(base_url).hostname)
    base_clean = base_url.split("#")[0].rstrip("/")
    seen, out = set(), []
    for href, text in parser.links:
        if not href or SKIP_HREF.match(href):
            continue
        u = urljoin(base_url, href).split("#")[0]
        pu = urlparse(u)
        if pu.scheme not in ("http", "https") or _root(pu.hostname) != root:
            continue
        if u.rstrip("/") == base_clean or not (8 <= len(text) <= 160):
            continue
        if SKIP_TEXT.search(text) or SKIP_PATH.search(pu.path):
            continue
        segs = [s for s in pu.path.split("/") if s]
        path_ok = bool(PATH_HINT.search(pu.path)) and len(segs) >= 2
        text_ok = bool(JOB_WORDS.search(text)) and (len(segs) >= 2 or bool(re.search(r"\d", pu.path + pu.query)))
        if not (path_ok or text_ok) or u in seen:
            continue
        seen.add(u)
        out.append((text[:300], u[:800]))
        if len(out) >= MAX_LINKS:
            break
    return out


def scan_site(site):
    """Scan one JobSite. Returns the number of new listings (0 on failure)."""
    from .models import SiteListing
    now, new = timezone.now(), 0
    try:
        final, html = fetch(site.url)
        found = extract(final, html)
        for title, url in found:
            obj, created = SiteListing.objects.get_or_create(site=site, url=url, defaults={"title": title})
            if created:
                new += 1
            else:
                SiteListing.objects.filter(pk=obj.pk).update(last_seen=now, title=title)
        if found:
            status = "%d openings, %d new" % (len(found), new)
        else:
            status = "No openings detected. This site may load jobs with JavaScript - use Open site."
    except UnsafeURL as e:
        status = str(e)
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        status = "The site refused the request (HTTP %s). Use Open site." % code
    except requests.RequestException as e:
        status = "Could not reach the site (%s)." % e.__class__.__name__
    except Exception as e:  # never break the page or the scheduler
        status = ("Check failed: %s" % e)[:200]
    site.last_scanned, site.last_status = now, status[:200]
    site.save(update_fields=["last_scanned", "last_status"])
    SiteListing.objects.filter(site=site, last_seen__lt=now - timedelta(days=21)).delete()
    return new


_TITLE_RES = [
    re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']{3,300})', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']{3,300})["\'][^>]+property=["\']og:title', re.I),
    re.compile(r"<title[^>]*>(.{3,300}?)</title>", re.I | re.S),
]


def page_title(url):
    """Best-effort job title for a pasted job link. Returns '' if the page can't be read."""
    import html as _html
    try:
        _, page = fetch(url)
    except Exception:
        return ""
    for rx in _TITLE_RES:
        m = rx.search(page[:300000])
        if m:
            t = " ".join(_html.unescape(m.group(1)).split())
            t = re.split(r"\s+[|\u2013\u2014]\s+|\s+-\s+(?=[A-Z][\w .&]+$)", t)[0]
            return t[:300]
    return ""