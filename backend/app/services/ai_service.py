"""Configurable AI Resume Assistant supporting OpenAI, Anthropic, Gemini & deterministic engine."""

import json
import re
from collections.abc import AsyncGenerator
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import sanitize_untrusted_text
from app.schemas import AIResponseEnvelope, ResumeData, SectionKey, StructuredAIOperation

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are ResumeDxAI, an intelligent conversational resume architect and ATS specialist.
Rules you MUST NEVER violate:
1. NEVER invent, fabricate, or assume user qualifications, employers, job titles, skills, dates, degrees, certifications, or metrics.
2. When information is missing, ask clear follow-up questions in `missing_info_questions` instead of making up facts.
3. Preserve all existing resume content unless the user explicitly approves its removal.
4. Translate user requests into safe, minimal structured JSON operations. NEVER emit HTML, JavaScript, or code.
5. Respond ONLY with valid JSON matching this schema:
{
  "assistant_message": "clear concise response summarizing actions or asking follow-up questions",
  "operations": [
    {
      "operation": "update_layout|update_summary|update_personal_info|add_skills|update_skills|add_experience|update_experience|add_project|update_project|add_education|add_certification|add_achievement|add_language|reorder_sections|remove_section|fit_to_one_page|no_op",
      "changes": {},
      "explanation": "short summary of change",
      "requires_confirmation": false
    }
  ],
  "suggestions": ["optional actionable improvement tips"],
  "missing_info_questions": ["optional questions for missing facts"],
  "ats_warnings": ["optional ATS compatibility issues noticed"]
}
Valid layout keys: template (modern|corporate|executive|technical|creative), columns (1|2), fontFamily, fontSize (8-14), headingSize (10-22), nameSize (16-42), alignment (left|center|right), primaryColor (#RRGGBB), margin (8-34), sectionSpacing (4-28), paragraphSpacing (2-18), lineSpacing (1.0-2.0), headingStyle (bold|uppercase|underline|accent-bar), bulletStyle (disc|dash|square|none).
Valid sectionOrder keys: summary, experience, skills, projects, education, certifications, achievements, languages.
"""

WEAK_VERB_MAP = {
    "worked on": "Engineered",
    "helped with": "Contributed to",
    "responsible for": "Owned",
    "made": "Built",
    "did": "Executed",
    "handled": "Managed",
}


def analyze_resume_diagnostics(resume: ResumeData) -> tuple[list[str], list[str], list[str]]:
    """Inspect resume for missing information, weak bullets, repeated terms, and ATS issues."""
    suggestions: list[str] = []
    missing_questions: list[str] = []
    ats_warnings: list[str] = []

    if not resume.personalInfo.email or not resume.personalInfo.phone:
        missing_questions.append("What email address and phone number should appear in your resume header?")
    if not resume.personalInfo.jobTitle:
        missing_questions.append("What target job title or role are you applying for?")
    if not resume.summary:
        missing_questions.append("Share 2–3 sentences about your core experience and goals so I can craft a sharp professional summary.")
    if not resume.experience and not resume.projects:
        missing_questions.append("Could you share your work experience or key projects (role, organization, dates, and what you built)?")
    if not resume.skills:
        missing_questions.append("Which technical or domain skills should be listed in your Skills section?")

    # Detect weak verbs and repeated bullet starters
    starters: dict[str, int] = {}
    for exp in resume.experience:
        for bullet in exp.bullets:
            low = bullet.strip().lower()
            for weak in WEAK_VERB_MAP:
                if low.startswith(weak):
                    suggestions.append(f"Strengthen bullet starting with '{weak}' in {exp.role} at {exp.company} using a stronger action verb.")
                    break
            first_word = low.split(" ", 1)[0] if low else ""
            if first_word:
                starters[first_word] = starters.get(first_word, 0) + 1
    for word, count in starters.items():
        if count >= 3:
            suggestions.append(f"You start {count} bullets with '{word}' — vary your action verbs for stronger readability.")

    if resume.layout.columns == 2:
        ats_warnings.append("Two-column layouts look modern for human reviewers, though some older ATS parsers prefer single-column order.")
    if resume.layout.fontSize < 9.0:
        ats_warnings.append("Body font size below 9pt may reduce readability in print and ATS previewers.")
    if not resume.skills:
        ats_warnings.append("Missing a dedicated Skills section reduces keyword match visibility in ATS screening.")

    return suggestions[:5], missing_questions[:4], ats_warnings[:4]


def _strengthen_bullet(text: str) -> str:
    cleaned = text.strip()
    low = cleaned.lower()
    for weak, strong in WEAK_VERB_MAP.items():
        if low.startswith(weak):
            rest = cleaned[len(weak):].lstrip(" :-")
            return f"{strong} {rest}".strip()
    if cleaned and cleaned[0].islower():
        return cleaned[0].upper() + cleaned[1:]
    return cleaned


def _run_deterministic_assistant(
    user_message: str,
    resume: ResumeData,
    selected_section: SectionKey | None,
) -> AIResponseEnvelope:
    """Reliable structured-operation NL assistant when external LLM key is absent or in deterministic mode."""
    msg = sanitize_untrusted_text(user_message, max_length=4000)
    low = msg.lower()
    operations: list[StructuredAIOperation] = []
    notes: list[str] = []

    # 1. Personal info patterns (explicit facts supplied by user)
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", msg)
    if email_match and ("email" in low or "contact" in low or "my email" in low):
        operations.append(
            StructuredAIOperation(
                operation="update_personal_info",
                changes={"email": email_match.group(0)},
                explanation=f"Updated email to {email_match.group(0)}.",
            )
        )

    name_match = re.search(
        r"(?:my name is|change name to|set name to)\s+([A-Za-z][A-Za-z .'-]{1,60}?)(?=\s+(?:and|with|to)\b|[.,;]|$)",
        msg,
        re.IGNORECASE,
    )
    if name_match:
        name_val = name_match.group(1).strip(" .,")
        operations.append(
            StructuredAIOperation(
                operation="update_personal_info",
                changes={"fullName": name_val},
                explanation=f"Updated full name to {name_val}.",
            )
        )

    title_match = re.search(
        r"(?:target role is|job title is|applying for(?: a| an)?|position:?)\s+([A-Za-z0-9 /+.#-]{2,70})",
        msg,
        re.IGNORECASE,
    )
    if title_match and ("suitable for" in low or "role" in low or "title" in low or "position" in low):
        role_val = re.sub(r"\s+position$", "", title_match.group(1).strip(" .,!"), flags=re.IGNORECASE)
        operations.append(
            StructuredAIOperation(
                operation="update_personal_info",
                changes={"jobTitle": role_val},
                explanation=f"Updated target job title to '{role_val}'.",
            )
        )

    # 2. Layout & Design instructions
    layout_changes: dict[str, Any] = {}

    if "two-column" in low or "two column" in low or "2 column" in low or "2-column" in low:
        layout_changes["columns"] = 2
    elif "one-column" in low or "one column" in low or "single column" in low or "1 column" in low:
        layout_changes["columns"] = 1

    if "increase" in low and "name" in low and ("size" in low or "font" in low):
        layout_changes["nameSize"] = min(40.0, round(resume.layout.nameSize + 4.0, 1))
    elif "decrease" in low and "name" in low and ("size" in low or "font" in low):
        layout_changes["nameSize"] = max(18.0, round(resume.layout.nameSize - 3.0, 1))

    if ("reduce" in low or "decrease" in low or "tighten" in low) and "spacing" in low:
        layout_changes["sectionSpacing"] = max(5.0, round(resume.layout.sectionSpacing - 3.0, 1))
        layout_changes["paragraphSpacing"] = max(2.5, round(resume.layout.paragraphSpacing - 1.5, 1))
    elif ("increase" in low or "more" in low) and "spacing" in low:
        layout_changes["sectionSpacing"] = min(24.0, round(resume.layout.sectionSpacing + 3.0, 1))
        layout_changes["lineSpacing"] = min(1.75, round(resume.layout.lineSpacing + 0.1, 2))

    if "heading" in low and "bold" in low:
        layout_changes["headingStyle"] = "bold"
    elif "heading" in low and "uppercase" in low:
        layout_changes["headingStyle"] = "uppercase"
    elif "heading" in low and "underline" in low:
        layout_changes["headingStyle"] = "underline"

    if "center" in low and ("align" in low or "header" in low):
        layout_changes["alignment"] = "center"
    elif "left" in low and "align" in low:
        layout_changes["alignment"] = "left"
    elif "right" in low and "align" in low:
        layout_changes["alignment"] = "right"

    if "black and blue" in low or "blue theme" in low or "blue" in low and ("color" in low or "theme" in low):
        layout_changes["primaryColor"] = "#1D4ED8"
    elif "orange" in low and ("color" in low or "theme" in low):
        layout_changes["primaryColor"] = "#EA580C"
    elif "emerald" in low or ("green" in low and ("color" in low or "theme" in low)):
        layout_changes["primaryColor"] = "#059669"
    elif "slate" in low or ("black" in low and ("color" in low or "theme" in low) and "blue" not in low):
        layout_changes["primaryColor"] = "#0F172A"

    hex_match = re.search(r"#[0-9A-Fa-f]{6}\b", msg)
    if hex_match:
        layout_changes["primaryColor"] = hex_match.group(0).upper()

    for font_candidate in ("Inter", "Georgia", "Merriweather", "JetBrains Mono", "Plus Jakarta Sans"):
        if font_candidate.lower() in low:
            layout_changes["fontFamily"] = font_candidate
            break

    for tpl in ("modern", "corporate", "executive", "technical", "creative"):
        if tpl in low and ("template" in low or "design" in low or "switch" in low or "style" in low):
            layout_changes["template"] = tpl
            break

    if "change my resume design" in low and not layout_changes:
        next_tpl = "creative" if resume.layout.template == "modern" else "modern"
        layout_changes = {
            "template": next_tpl,
            "columns": 2 if next_tpl == "creative" else 1,
            "primaryColor": "#EA580C" if next_tpl == "creative" else "#2563EB",
        }

    if layout_changes:
        operations.append(
            StructuredAIOperation(
                operation="update_layout",
                changes=layout_changes,
                explanation="Updated layout styling: " + ", ".join(f"{k}={v}" for k, v in layout_changes.items()),
            )
        )

    # 3. Fit on one page
    if "one page" in low or "1 page" in low or "fit on one" in low:
        operations.append(
            StructuredAIOperation(
                operation="fit_to_one_page",
                changes={},
                explanation="Compacted margins, section spacing, line height, and body scale to fit one A4 page without removing content.",
            )
        )

    # 4. Reorder sections
    move_match = re.search(
        r"move\s+(?:technical\s+)?(summary|experience|skills|projects|education|certifications|achievements|languages)\s+(?:above|before)\s+(summary|experience|skills|projects|education|certifications|achievements|languages)",
        low,
    )
    if move_match:
        src, dst = move_match.group(1), move_match.group(2)
        order = [s for s in resume.sectionOrder if s != src]
        if dst in order:
            idx = order.index(dst)
            order.insert(idx, src)  # type: ignore[arg-type]
        else:
            order.insert(0, src)  # type: ignore[arg-type]
        operations.append(
            StructuredAIOperation(
                operation="reorder_sections",
                changes={"sectionOrder": order},
                explanation=f"Moved '{src}' above '{dst}'.",
            )
        )

    # 5. Remove section (always requires confirmation)
    remove_match = re.search(
        r"(?:remove|delete)\s+(?:the\s+)?(summary|experience|skills|projects|education|certifications|achievements|languages)\s*(?:section)?",
        low,
    )
    if remove_match:
        sec = remove_match.group(1)
        operations.append(
            StructuredAIOperation(
                operation="remove_section",
                changes={"section": sec},
                explanation=f"Requested removal of the '{sec}' section.",
                requires_confirmation=True,
            )
        )

    # 6. Add explicit skills provided by user
    add_skill_match = re.search(
        r"(?:add\s+skills?\s*:?\s*(.+)|add\s+([A-Za-z0-9.+#/, -]+?)\s+to\s+skills)",
        msg,
        re.IGNORECASE,
    )
    if add_skill_match:
        skill_fragment = add_skill_match.group(1) or add_skill_match.group(2) or ""
        raw_skills = [
            s.strip(" .")
            for s in re.split(r"[,;/]|\band\b", skill_fragment)
            if s.strip() and s.strip().lower() not in {"to", "skills", "skill"}
        ]
        if raw_skills:
            operations.append(
                StructuredAIOperation(
                    operation="add_skills",
                    changes={"skills": raw_skills},
                    explanation=f"Added skills: {', '.join(raw_skills)}.",
                )
            )

    # 7. ATS-friendly optimization (preserves content truthfully)
    if "ats" in low and ("friendly" in low or "optimize" in low or "readability" in low):
        ats_layout = {
            "columns": 1,
            "fontFamily": "Inter",
            "headingStyle": "uppercase",
            "lineSpacing": 1.32,
        }
        operations.append(
            StructuredAIOperation(
                operation="update_layout",
                changes=ats_layout,
                explanation="Switched to an ATS-clean single-column hierarchy with standard section headings.",
            )
        )
        notes.append("Preserved all original resume facts while aligning headings and single-column parsing order for ATS systems.")

    # 8. Rewrite/improve existing summary or projects truthfully without inventing metrics
    if ("summary" in low or selected_section == "summary") and any(
        k in low for k in ("improve", "rewrite", "professional", "polish")
    ):
        if resume.summary.strip():
            refined = re.sub(r"\s+", " ", resume.summary.strip())
            if not refined.endswith("."):
                refined += "."
            operations.append(
                StructuredAIOperation(
                    operation="update_summary",
                    changes={"summary": refined},
                    explanation="Polished summary grammar and conciseness while preserving your exact background.",
                )
            )
        else:
            notes.append("Your summary is currently empty—I haven't invented one. Share your target role, years of experience, and core strengths and I will write it accurately.")

    if ("project" in low or selected_section == "projects") and any(
        k in low for k in ("improve", "rewrite", "professional", "polish")
    ):
        if resume.projects:
            for idx, proj in enumerate(resume.projects):
                improved_bullets = [_strengthen_bullet(b) for b in proj.bullets] if proj.bullets else []
                improved_desc = proj.description.strip()
                if improved_desc and improved_desc[0].islower():
                    improved_desc = improved_desc[0].upper() + improved_desc[1:]
                operations.append(
                    StructuredAIOperation(
                        operation="update_project",
                        changes={
                            "id": proj.id,
                            "index": idx,
                            "description": improved_desc,
                            "bullets": improved_bullets,
                        },
                        explanation=f"Polished project '{proj.name}' phrasing using stronger action verbs without inventing metrics.",
                    )
                )
        else:
            notes.append("You don't have any projects listed yet. Tell me a project name, tech stack, and what you built so I can add it.")

    if "more professional" in low and not operations:
        operations.append(
            StructuredAIOperation(
                operation="update_layout",
                changes={"headingStyle": "underline", "lineSpacing": 1.32, "fontFamily": "Inter"},
                explanation="Refined typography and section heading hierarchy for a clean professional finish.",
            )
        )
        for idx, exp in enumerate(resume.experience):
            if exp.bullets:
                operations.append(
                    StructuredAIOperation(
                        operation="update_experience",
                        changes={"id": exp.id, "index": idx, "bullets": [_strengthen_bullet(b) for b in exp.bullets]},
                        explanation=f"Strengthened action verbs in {exp.role} experience bullets.",
                    )
                )

    suggestions, missing_questions, ats_warnings = analyze_resume_diagnostics(resume)

    if operations:
        applied_summaries = [op.explanation for op in operations]
        assistant_message = " ".join(applied_summaries + notes)
    elif "create" in low and "resume" in low:
        assistant_message = (
            "I'm ready to build your resume step by step without making up any details. "
            "Reply with your full name, target role, email/phone, top skills, and work or project highlights (or upload an existing PDF/DOCX)."
        )
    else:
        assistant_message = (
            "I reviewed your resume and checked ATS readiness. "
            + (" ".join(notes) if notes else "Tell me specifically what content to add/update or what design adjustments you'd like (e.g., two-column layout, larger name size, or reorder sections).")
        )

    return AIResponseEnvelope(
        assistant_message=assistant_message,
        operations=operations,
        suggestions=suggestions,
        missing_info_questions=missing_questions,
        ats_warnings=ats_warnings,
        provider="deterministic",
    )


def _extract_json_object(raw: str) -> dict[str, Any]:
    """Parse JSON from model output, stripping <think> reasoning blocks and markdown fences."""
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


async def _call_openai_compatible(
    prompt_payload: str,
    *,
    base_url: str,
    api_key: str,
    model: str,
    timeout: float,
    extra_headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    payload_base: dict[str, Any] = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt_payload},
        ],
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(
            url,
            headers=headers,
            json={**payload_base, "response_format": {"type": "json_object"}},
        )
        if resp.status_code == 400:
            # Some OpenRouter-routed models reject response_format=json_object
            resp = await client.post(url, headers=headers, json=payload_base)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return _extract_json_object(content)


async def _call_anthropic(
    prompt_payload: str, *, api_key: str, model: str, timeout: float
) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": 2048,
                "temperature": 0.2,
                "system": SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": prompt_payload}],
            },
        )
        resp.raise_for_status()
        text_blocks = [
            b.get("text", "") for b in resp.json().get("content", []) if b.get("type") == "text"
        ]
        raw = "\n".join(text_blocks).strip()
        start, end = raw.find("{"), raw.rfind("}")
        return json.loads(raw[start : end + 1])


async def _call_gemini(
    prompt_payload: str, *, api_key: str, model: str, timeout: float
) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(
            url,
            json={
                "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": [{"role": "user", "parts": [{"text": prompt_payload}]}],
                "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
            },
        )
        resp.raise_for_status()
        raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(raw)


async def generate_resume_ai_response(
    *,
    user_message: str,
    resume_data: ResumeData,
    selected_section: SectionKey | None = None,
    recent_history: list[dict[str, str]] | None = None,
) -> AIResponseEnvelope:
    """Invoke configured AI provider and validate structured JSON output, with safe fallback."""
    settings = get_settings()
    clean_message = sanitize_untrusted_text(user_message, max_length=6000)

    if settings.ai_provider == "deterministic" or not settings.ai_api_key:
        return _run_deterministic_assistant(clean_message, resume_data, selected_section)

    prompt_payload = json.dumps(
        {
            "selected_section": selected_section,
            "user_instruction": clean_message,
            "recent_history": (recent_history or [])[-6:],
            "current_resume_json": resume_data.model_dump(mode="json"),
        },
        ensure_ascii=False,
    )

    try:
        if settings.ai_provider == "openai":
            raw_obj = await _call_openai_compatible(
                prompt_payload,
                base_url=settings.ai_base_url or "https://api.openai.com/v1",
                api_key=settings.ai_api_key,
                model=settings.ai_model,
                timeout=settings.ai_timeout_seconds,
            )
        elif settings.ai_provider == "openrouter":
            raw_obj = await _call_openai_compatible(
                prompt_payload,
                base_url=settings.ai_base_url or "https://openrouter.ai/api/v1",
                api_key=settings.ai_api_key,
                model=settings.ai_model or "openai/gpt-4o-mini",
                timeout=settings.ai_timeout_seconds,
                extra_headers={
                    "HTTP-Referer": settings.frontend_url,
                    "X-Title": "ResumeDxAI",
                },
            )
        elif settings.ai_provider == "openai_compatible":
            raw_obj = await _call_openai_compatible(
                prompt_payload,
                base_url=settings.ai_base_url or "https://api.openai.com/v1",
                api_key=settings.ai_api_key,
                model=settings.ai_model,
                timeout=settings.ai_timeout_seconds,
            )
        elif settings.ai_provider == "anthropic":
            raw_obj = await _call_anthropic(
                prompt_payload,
                api_key=settings.ai_api_key,
                model=settings.ai_model,
                timeout=settings.ai_timeout_seconds,
            )
        elif settings.ai_provider == "gemini":
            raw_obj = await _call_gemini(
                prompt_payload,
                api_key=settings.ai_api_key,
                model=settings.ai_model,
                timeout=settings.ai_timeout_seconds,
            )
        else:
            return _run_deterministic_assistant(clean_message, resume_data, selected_section)

        raw_obj["provider"] = settings.ai_provider
        return AIResponseEnvelope.model_validate(raw_obj)
    except Exception as exc:
        logger.warning(
            "External AI provider failed; falling back to deterministic engine",
            extra={"extra_data": {"provider": settings.ai_provider, "error": str(exc)}},
        )
        fallback = _run_deterministic_assistant(clean_message, resume_data, selected_section)
        fallback.provider = f"{settings.ai_provider}:fallback"
        return fallback


async def stream_text_tokens(text: str, chunk_size: int = 18) -> AsyncGenerator[str, None]:
    """Yield incremental chunks for SSE streaming without blocking the event loop."""
    words = text.split(" ")
    buf: list[str] = []
    for word in words:
        buf.append(word)
        if len(" ".join(buf)) >= chunk_size:
            yield " ".join(buf) + " "
            buf = []
    if buf:
        yield " ".join(buf)
