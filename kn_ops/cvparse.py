"""KaziNova CV reader: PDF and Word (.docx) -> text -> structured fields."""
import io
import re

SECTIONS = {
    "summary": r"(professional\s+)?(summary|profile|about\s+me|career\s+objective|objective|personal\s+statement)",
    "experience": r"(work\s+|professional\s+|employment\s+)?(experience|history|employment)|career\s+history",
    "education": r"education(al)?(\s+background|\s+history)?|academic\s+(background|qualifications)|qualifications",
    "skills": r"(key\s+|core\s+|technical\s+|professional\s+)?(skills|competencies|competences|expertise)(\s+&\s+\w+)?",
    "certifications": r"certifications?|certificates|licen[cs]es|training(s)?|courses",
    "languages": r"languages?",
    "projects": r"projects?",
    "achievements": r"achievements?|awards?|honou?rs",
    "referees": r"referees?|references?",
    "interests": r"interests|hobbies",
}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"(\+?\d{1,3}[\s-]?)?(\(?\d{2,4}\)?[\s-]?)\d{3}[\s-]?\d{3,4}")
LINKEDIN = re.compile(r"(https?://)?(www\.)?linkedin\.com/[^\s,;|]+", re.I)
GITHUB = re.compile(r"(https?://)?(www\.)?github\.com/[^\s,;|]+", re.I)
URL = re.compile(r"https?://[^\s,;|]+", re.I)
PLACES = ("nairobi", "mombasa", "kisumu", "nakuru", "eldoret", "thika", "kenya", "uganda", "tanzania", "rwanda",
          "kampala", "dar es salaam", "kigali", "addis", "lagos", "accra", "johannesburg", "remote")


class CVError(Exception):
    pass


def extract_text(data, filename):
    name = (filename or "").lower()
    if name.endswith(".pdf") or data[:4] == b"%PDF":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise CVError("PDF support is not installed on the server (pypdf).")
        try:
            r = PdfReader(io.BytesIO(data))
            if r.is_encrypted:
                try:
                    r.decrypt("")
                except Exception:
                    raise CVError("This PDF is password-protected. Remove the password and try again.")
            text = "\n".join((p.extract_text() or "") for p in r.pages[:12])
        except CVError:
            raise
        except Exception as e:
            raise CVError("Could not read this PDF (%s)." % e.__class__.__name__)
        if len(text.strip()) < 40:
            raise CVError("This PDF looks like a scanned image, so its text can't be read. Upload the Word version or a PDF saved from Word/Google Docs.")
        return text
    if name.endswith(".docx") or data[:2] == b"PK":
        try:
            import docx
        except ImportError:
            raise CVError("Word support is not installed on the server (python-docx).")
        try:
            d = docx.Document(io.BytesIO(data))
        except Exception:
            raise CVError("Could not read this Word file. Save it as .docx and try again.")
        lines = []
        for sec in d.sections:
            for p in sec.header.paragraphs:
                lines.append(p.text)
        body = d.element.body
        for child in body.iterchildren():
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "p":
                lines.append("".join(t.text or "" for t in child.iter() if t.tag.endswith("}t")))
            elif tag == "tbl":
                for row in child.iter():
                    if row.tag.endswith("}tr"):
                        cells = []
                        for c in row.iter():
                            if c.tag.endswith("}tc"):
                                cells.append(" ".join(t.text or "" for t in c.iter() if t.tag.endswith("}t")).strip())
                        lines.append("\n".join(x for x in cells if x))
        return "\n".join(lines)
    if name.endswith(".doc"):
        raise CVError("Old .doc files aren't supported. In Word, choose File > Save As > Word Document (.docx), then upload that.")
    if name.endswith((".txt", ".md")):
        return data.decode("utf-8", errors="replace")
    raise CVError("Upload a PDF or Word (.docx) file.")


def _clean(lines):
    out = []
    for l in lines:
        l = re.sub(r"[\u2022\u25cf\u25aa\u2023\u2043\u2219\uf0b7\uf0a7]", "-", l)
        l = re.sub(r"[ \t\u00a0]+", " ", l).strip()
        out.append(l)
    return out


def _heading(line):
    s = re.sub(r"[:\-_|#*]+$", "", line.strip()).strip()
    if not s or len(s) > 45:
        return None
    low = s.lower()
    for key, rx in SECTIONS.items():
        if re.fullmatch(rx, low):
            return key
    return None


def parse(text):
    lines = _clean(text.splitlines())
    joined = "\n".join(lines)
    res = {}
    m = EMAIL.search(joined)
    if m:
        res["email"] = m.group(0)
    for m in PHONE.finditer(joined):
        digits = re.sub(r"\D", "", m.group(0))
        if 9 <= len(digits) <= 13 and not re.fullmatch(r"(19|20)\d{2}(19|20)\d{2}", digits):
            res["phone"] = m.group(0).strip()
            break
    m = LINKEDIN.search(joined)
    if m:
        res["linkedin"] = m.group(0) if m.group(0).startswith("http") else "https://" + m.group(0)
    m = GITHUB.search(joined)
    if m:
        res["github"] = m.group(0) if m.group(0).startswith("http") else "https://" + m.group(0)
    for m in URL.finditer(joined):
        u = m.group(0)
        if "linkedin" not in u and "github" not in u:
            res["website"] = u
            break

    # name + headline: first meaningful lines before any section
    top = []
    for l in lines[:15]:
        if not l:
            continue
        if _heading(l):
            break
        top.append(l)
    for i, l in enumerate(top):
        if EMAIL.search(l) or PHONE.search(l) or URL.search(l) or re.search(r"curriculum|resume|\bcv\b", l, re.I):
            continue
        words = l.split()
        if 2 <= len(words) <= 5 and all(re.fullmatch(r"[A-Za-z'\-.]+", w) for w in words):
            res["full_name"] = " ".join(w.capitalize() if w.isupper() else w for w in words)
            parts = res["full_name"].split()
            res["first_name"], res["last_name"] = parts[0], " ".join(parts[1:])
            for nxt in top[i + 1:i + 3]:
                if not (EMAIL.search(nxt) or PHONE.search(nxt) or URL.search(nxt)) and 3 <= len(nxt) <= 90:
                    res["headline"] = nxt.strip(" |-")
                    break
            break
    for l in lines[:40]:
        mm = re.search(r"(location|address|based in)\s*[:\-]\s*(.+)", l, re.I)
        if mm:
            res["location"] = mm.group(2).strip()[:100]
            break
    if "location" not in res:
        for l in top:
            for seg in re.split(r"[|\u2022\u00b7]|\s{2,}", l):
                seg = seg.strip(" ,-")
                if seg and any(p in seg.lower() for p in PLACES) and not (EMAIL.search(seg) or PHONE.search(seg) or URL.search(seg)) and len(seg) < 60:
                    res["location"] = seg
                    break
            if "location" in res:
                break

    # sections
    cur, buf = None, {}
    for l in lines:
        h = _heading(l)
        if h:
            cur = h
            buf.setdefault(cur, [])
            continue
        if cur:
            buf[cur].append(l)
    for k, v in buf.items():
        txt = "\n".join(v).strip()
        txt = re.sub(r"\n{3,}", "\n\n", txt)
        if txt:
            res[k] = txt[:6000]
    if "skills" in res:
        items = re.split(r"[\n,;|\u2022]|\s-\s|^-\s", res["skills"], flags=re.M)
        items = [re.sub(r"^[-\s]+", "", i).strip() for i in items]
        res["skills_list"] = [i for i in items if 1 < len(i) <= 60][:40]
        res["skills"] = ", ".join(res["skills_list"])
    if "summary" not in res:
        paras = [p for p in re.split(r"\n\s*\n", joined) if len(p) > 120 and not _heading(p.split("\n")[0])]
        if paras:
            res["summary"] = paras[0].strip()[:1500]
    years = [int(y) for y in re.findall(r"\b(19[89]\d|20[0-4]\d)\b", res.get("experience", ""))]
    if years:
        res["years_experience"] = max(0, min(50, max(years) - min(years)))
    res["text"] = joined[:20000]
    return res


def read_cv(data, filename):
    return parse(extract_text(data, filename))