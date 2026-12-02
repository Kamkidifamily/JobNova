import re
from collections import Counter
from html import unescape

STOPWORDS = {"the","and","for","with","that","this","from","your","you","are","our","will","have","has","job","role","work","into","their","they","who","all","any","not","but","use","using","years","year","team","skills","ability","required","preferred","about","across","within","including","must","can","day"}

def clean_text(value):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", unescape(value or ""))).strip()

def keywords(value, limit=24):
    words = re.findall(r"[A-Za-z][A-Za-z+#.-]{2,}", clean_text(value).lower())
    counts = Counter(w.strip(".-") for w in words if w not in STOPWORDS)
    return [word for word, _ in counts.most_common(limit)]

def build_match(profile, job):
    job_terms = keywords(f"{job.title} {job.requirements} {job.description}")
    profile_text = " ".join([profile.headline, profile.professional_summary, profile.skills, profile.experience, profile.education, profile.certifications]).lower()
    matched = [term for term in job_terms if term in profile_text]
    missing = [term for term in job_terms if term not in profile_text]
    score = round((len(matched) / max(len(job_terms), 1)) * 100)
    return min(score, 98), matched[:12], missing[:10]

def tailor_documents(profile, job):
    score, matched, missing = build_match(profile, job)
    lead_skills = ", ".join(matched[:8]) or profile.skills or "relevant professional capabilities"
    cv = f"""{profile.full_name or profile.user.get_full_name() or profile.user.username}
{profile.headline}
{profile.location} | {profile.email} | {profile.phone}

TARGET ROLE
{job.title} — {job.company}

PROFESSIONAL SUMMARY
{profile.professional_summary}

ROLE-ALIGNED STRENGTHS
{lead_skills}

EXPERIENCE
{profile.experience}

EDUCATION
{profile.education}

CERTIFICATIONS
{profile.certifications}
""".strip()
    first_name = (profile.full_name or profile.user.first_name or "Candidate").split()[0]
    cover = f"""Dear Hiring Team,

I am applying for the {job.title} position at {job.company}. My background in {lead_skills} aligns with the priorities described for this role.

{profile.professional_summary}

In my recent work, I have developed practical experience that can support {job.company}'s goals, including:
{profile.experience}

I would welcome the opportunity to discuss how my experience can contribute to your team. Thank you for your consideration.

Kind regards,
{profile.full_name or first_name}""".strip()
    return {"score": score, "matched": matched, "missing": missing, "cv": cv, "cover_letter": cover}
