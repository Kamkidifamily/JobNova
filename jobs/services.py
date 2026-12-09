import re
from collections import Counter
from html import unescape

STOPWORDS = {"the","and","for","with","that","this","from","your","you","are","our","will","have","has","job","role","work","into","their","they","who","all","any","not","but","use","using","years","year","team","skills","ability","required","preferred","about","across","within","including","must","can","day","position","candidate","responsibilities","requirements"}


def clean_text(value):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", unescape(value or ""))).strip()


def keywords(value, limit=30):
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{2,}", clean_text(value).lower())
    counts = Counter(w.strip(".-/") for w in words if w not in STOPWORDS)
    return [word for word, _ in counts.most_common(limit)]


def _lines(value):
    return [clean_text(x).strip(" -•\t") for x in re.split(r"[\r\n]+", value or "") if clean_text(x)]


def _skill_list(value):
    return [clean_text(x) for x in re.split(r"[,;\n]+", value or "") if clean_text(x)]


def _rank_evidence(lines, terms, requested_terms=()):
    wanted = set(terms) | set(requested_terms)
    scored = []
    for index, line in enumerate(lines):
        low = line.lower()
        score = sum(3 for term in wanted if term and term in low)
        score += 2 if re.search(r"\b\d+(?:[.,]\d+)?%?\b", line) else 0
        score += 1 if re.search(r"\b(led|built|created|delivered|improved|increased|reduced|managed|designed|implemented|launched|coordinated|analyzed|developed)\b", low) else 0
        scored.append((score, -index, line))
    scored.sort(reverse=True)
    return [line for _, _, line in scored]


def build_match(profile, job):
    job_terms = keywords(f"{job.title} {job.requirements} {job.description}")
    profile_text = " ".join([profile.headline, profile.professional_summary, profile.skills, profile.experience, profile.education, profile.certifications]).lower()
    matched = [term for term in job_terms if term in profile_text]
    missing = [term for term in job_terms if term not in profile_text]
    score = round((len(matched) / max(len(job_terms), 1)) * 100)
    return min(score, 98), matched[:14], missing[:10]


def tailor_documents(profile, job, template=None, referees=(), emphasis=""):
    """Create truthful, ATS-friendly drafts using only evidence the user supplied."""
    score, matched, missing = build_match(profile, job)
    requested_terms = keywords(" ".join(filter(None, [emphasis, getattr(template, "instructions", "")])), limit=12)
    job_terms = keywords(f"{job.title} {job.requirements} {job.description}", limit=36)

    skills = _skill_list(profile.skills)
    ranked_skills = sorted(skills, key=lambda skill: (sum(t in skill.lower() for t in job_terms + requested_terms), -skills.index(skill)), reverse=True)
    lead_skills = ranked_skills[:12]
    experience = _rank_evidence(_lines(profile.experience), job_terms, requested_terms)
    education = _lines(profile.education)
    certifications = _lines(profile.certifications)

    name = profile.full_name or profile.user.get_full_name() or profile.user.username
    contact = [profile.location, profile.email or profile.user.email, profile.phone]
    links = [profile.linkedin_url, profile.portfolio_url]
    contact_line = " | ".join(x for x in contact if x)
    link_line = " | ".join(x for x in links if x)

    cv_parts = [name]
    if profile.headline:
        cv_parts.append(profile.headline)
    if contact_line:
        cv_parts.append(contact_line)
    if link_line:
        cv_parts.append(link_line)
    cv_parts.extend(["", "TARGET ROLE", f"{job.title} — {job.company}"])
    if profile.professional_summary:
        cv_parts.extend(["", "PROFESSIONAL SUMMARY", clean_text(profile.professional_summary)])
    if lead_skills:
        cv_parts.extend(["", "CORE SKILLS", " • ".join(lead_skills)])
    if experience:
        cv_parts.extend(["", "SELECTED EXPERIENCE"] + [f"• {line}" for line in experience])
    if education:
        cv_parts.extend(["", "EDUCATION"] + education)
    if certifications:
        cv_parts.extend(["", "CERTIFICATIONS"] + certifications)

    available = [r for r in referees if getattr(r, "is_available", True)]
    if available:
        cv_parts.extend(["", "REFEREES"])
        for ref in available:
            role = ", ".join(x for x in [ref.job_title, ref.organization] if x)
            details = " | ".join(x for x in [ref.email, ref.phone] if x)
            line = ref.full_name
            if role:
                line += f" — {role}"
            if ref.relationship:
                line += f" ({ref.relationship})"
            cv_parts.append(line)
            if details:
                cv_parts.append(details)

    evidence = experience[:3]
    first_name = name.split()[0] if name else "Candidate"
    opening = f"I am applying for the {job.title} position at {job.company}."
    alignment = ""
    if lead_skills:
        alignment = " My background includes " + ", ".join(lead_skills[:5]) + ", which align with the role's stated priorities."
    cover_parts = ["Dear Hiring Team,", "", opening + alignment]
    if profile.professional_summary:
        cover_parts.extend(["", clean_text(profile.professional_summary)])
    if evidence:
        cover_parts.extend(["", "Relevant evidence from my experience includes:"] + [f"• {line}" for line in evidence])
    cover_parts.extend(["", f"I would welcome the opportunity to discuss how this experience could support {job.company}. Thank you for considering my application.", "", "Kind regards,", name or first_name])

    return {
        "score": score,
        "matched": matched,
        "missing": missing,
        "cv": "\n".join(cv_parts).strip(),
        "cover_letter": "\n".join(cover_parts).strip(),
    }
