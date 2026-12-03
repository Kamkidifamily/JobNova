import inspect, pathlib, re, zipfile
from django.conf import settings
from django.urls import resolve
base = pathlib.Path(settings.BASE_DIR)
view = resolve("/library/").func
view = getattr(view, "view_class", view)
src = pathlib.Path(inspect.getsourcefile(view))
app = src.parent
files = {src}
for name in ("forms.py", "models.py", "urls.py"):
    if (app / name).exists(): files.add(app / name)
for p in base.rglob("*.py"):
    s = str(p)
    if re.search(r"(\.venv|site-packages|_backup|_before|migrations)", s): continue
    t = p.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"(pypdf|PyPDF2|pdfplumber|fitz|pdfminer|import docx|docx2txt|def (parse|extract)_?\w*(cv|resume))", t, re.I):
        files.add(p)
for p in base.rglob("*.html"):
    if "library" in p.name.lower() and "_backup" not in str(p): files.add(p)
out = pathlib.Path.home() / "Desktop" / "kazinova-cv-code.zip"
with zipfile.ZipFile(out, "w") as z:
    for f in sorted(files): z.write(f, f.relative_to(base))
print("View:", view.__module__ + "." + view.__name__)
print("Saved", len(files), "files to", out)
