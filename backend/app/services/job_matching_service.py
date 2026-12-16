"""Job description keyword extraction, ATS compatibility reporting, and truthful tailoring."""

import re

from app.core.security import sanitize_untrusted_text
from app.schemas import JobMatchReport, ResumeData

COMMON_TECH_AND_ROLE_SKILLS = [
    "python", "typescript", "javascript", "react", "next.js", "nextjs", "fastapi", "django", "flask",
    "node.js", "postgresql", "postgres", "sql", "nosql", "mongodb", "redis", "aws", "gcp", "azure",
    "docker", "kubernetes", "git", "ci/cd", "rest", "graphql", "tailwind", "pydantic", "sqlalchemy",
    "alembic", "playwright", "pytest", "llm", "ai", "machine learning", "nlp", "rag", "langchain",
    "openai", "anthropic", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "java", "go",
    "c++", "linux", "microservices", "agile", "scrum", "product management", "system design",
    "testing", "accessibility", "seo", "performance", "security", "oauth", "jwt", "razorpay", "stripe",
]

ATS_DISCLAIMER = (
    "An ATS compatibility score measures keyword alignment and structural readability only; "
    "it does not guarantee an interview or job selection."
)


def _extract_jd_skills(jd_text: str) -> list[str]:
    low = jd_text.lower()
    found: list[str] = []
    for skill in COMMON_TECH_AND_ROLE_SKILLS:
        pattern = rf"(?<![a-z0-9]){re.escape(skill)}(?![a-z0-9])"
        if re.search(pattern, low):
            canonical = skill.upper() if skill in {"sql", "aws", "gcp", "ai", "nlp", "rag", "llm", "jwt", "seo"} else skill.title()
            if skill == "next.js" or skill == "nextjs":
                canonical = "Next.js"
            elif skill == "fastapi":
                canonical = "FastAPI"
            elif skill == "postgresql" or skill == "postgres":
                canonical = "PostgreSQL"
            elif skill == "typescript":
                canonical = "TypeScript"
            elif skill == "javascript":
                canonical = "JavaScript"
            elif skill == "ci/cd":
                canonical = "CI/CD"
            if canonical not in found:
                found.append(canonical)

    # Also capture capitalized multi-letter acronyms/tools from JD
    for token in re.findall(r"\b[A-Z][A-Za-z0-9.+#-]{1,20}\b", jd_text):
        if token.lower() not in {"the", "and", "for", "with", "you", "our", "are", "will", "this", "that"}:
            if len(found) < 20 and token not in found and any(c.isupper() for c in token):
                if token.lower() in {"api", "apis", "html", "css", "json", "ocr", "pdf", "saas", "b2b"}:
                    found.append(token)
    return found[:20]


def analyze_job_match(
    resume: ResumeData,
    *,
    job_description: str,
    target_role: str | None = None,
    apply_truthful_tailoring: bool = False,
) -> tuple[JobMatchReport, ResumeData]:
    """Compare job requirements against resume truthfully without inventing missing skills."""
    clean_jd = sanitize_untrusted_text(job_description, max_length=20000)
    resolved_role = (target_role or "").strip()
    if not resolved_role:
        first_line = clean_jd.splitlines()[0].strip() if clean_jd.splitlines() else "Target Role"
        resolved_role = first_line[:90]

    required_skills = _extract_jd_skills(clean_jd)
    skills_lower = {s.lower() for s in resume.skills}

    experience_corpus = " ".join(
        [resume.summary, resume.personalInfo.jobTitle]
        + [f"{e.role} {e.company} " + " ".join(e.bullets) for e in resume.experience]
        + [f"{p.name} {p.description} " + " ".join(p.technologies + p.bullets) for p in resume.projects]
    ).lower()

    matched: list[str] = []
    weakly_represented: list[str] = []
    missing: list[str] = []

    for skill in required_skills:
        s_low = skill.lower()
        in_skills = s_low in skills_lower or any(s_low in sk for sk in skills_lower)
        mentions_in_exp = len(re.findall(rf"(?<![a-z0-9]){re.escape(s_low)}(?![a-z0-9])", experience_corpus))
        if in_skills and mentions_in_exp >= 1:
            matched.append(skill)
        elif in_skills or mentions_in_exp == 1:
            weakly_represented.append(skill)
            matched.append(skill)
        else:
            missing.append(skill)

    if required_skills:
        ratio = (len(matched) - 0.35 * len(weakly_represented)) / len(required_skills)
        score = max(12, min(96, int(round(ratio * 85 + (10 if resume.layout.columns == 1 else 4)))))
    else:
        score = 65 if resume.summary and resume.skills else 40

    recommendations: list[str] = []
    if weakly_represented:
        recommendations.append(
            f"Highlight your existing experience with {', '.join(weakly_represented[:5])} directly in project or work bullet points."
        )
    if missing:
        recommendations.append(
            f"The job mentions {', '.join(missing[:5])}, which are not currently on your resume. Only add them if you genuinely have experience with them."
        )
    if resume.layout.columns == 2:
        recommendations.append("Consider single-column layout when applying through strict legacy ATS portals.")
    if not resume.summary:
        recommendations.append("Add a concise professional summary tailored to your genuine experience for this role.")

    # Truthful summary suggestion using ONLY matched skills already on the resume
    matched_preview = ", ".join(matched[:5])
    tailored_summary: str | None = None
    if matched_preview:
        base_summary = resume.summary.strip()
        if base_summary:
            tailored_summary = (
                f"{base_summary.rstrip('.')} Focused on applying {matched_preview} for {resolved_role} responsibilities."
            )[:2400]
        else:
            tailored_summary = (
                f"Candidate targeting {resolved_role} with verified background in {matched_preview}."
            )[:2400]

    updated_resume = ResumeData.model_validate(resume.model_dump())
    applied = False
    if apply_truthful_tailoring and tailored_summary:
        updated_resume.summary = tailored_summary
        if not updated_resume.personalInfo.jobTitle:
            updated_resume.personalInfo.jobTitle = resolved_role
        applied = True

    report = JobMatchReport(
        target_role=resolved_role,
        ats_compatibility_score=score,
        disclaimer=ATS_DISCLAIMER,
        required_skills=required_skills,
        matched_skills=matched,
        missing_skills=missing,
        weakly_represented_skills=weakly_represented,
        recommended_improvements=recommendations,
        tailored_summary_suggestion=tailored_summary,
        tailored_applied=applied,
    )
    return report, updated_resume
