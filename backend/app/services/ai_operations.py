"""Strict validation and safe deterministic execution of structured AI resume operations."""

import copy
import re
import uuid
from typing import Any

from pydantic import ValidationError

from app.schemas import (
    CertificationItem,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    ResumeData,
    ResumeLayout,
    SectionKey,
    StructuredAIOperation,
)

ALLOWED_LAYOUT_KEYS = {
    "template",
    "columns",
    "fontFamily",
    "fontSize",
    "headingSize",
    "nameSize",
    "alignment",
    "primaryColor",
    "margin",
    "sectionSpacing",
    "paragraphSpacing",
    "lineSpacing",
    "headingStyle",
    "bulletStyle",
}

ALLOWED_PERSONAL_KEYS = {
    "fullName",
    "jobTitle",
    "email",
    "phone",
    "location",
    "linkedin",
    "portfolio",
}

ALLOWED_SECTIONS: set[str] = {
    "summary",
    "experience",
    "skills",
    "projects",
    "education",
    "certifications",
    "achievements",
    "languages",
}

HTML_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(value: str) -> str:
    """Reject/strip raw HTML tags from AI strings."""
    return HTML_TAG_RE.sub("", value).strip()


def _sanitize_nested(obj: Any) -> Any:
    if isinstance(obj, str):
        return _strip_html(obj)
    if isinstance(obj, list):
        return [_sanitize_nested(item) for item in obj]
    if isinstance(obj, dict):
        return {k: _sanitize_nested(v) for k, v in obj.items()}
    return obj


def apply_validated_operations(
    resume_data: ResumeData,
    operations: list[StructuredAIOperation],
    *,
    confirm_destructive: bool = False,
) -> tuple[ResumeData, list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Validate and apply structured AI operations onto ResumeData.

    Returns (updated_resume, applied_ops, pending_confirmations).
    Never executes arbitrary code or raw HTML.
    """
    working = ResumeData.model_validate(copy.deepcopy(resume_data.model_dump()))
    applied: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []

    for op in operations:
        clean_changes = _sanitize_nested(op.changes)

        if op.operation == "no_op":
            applied.append({"operation": op.operation, "changes": {}, "explanation": op.explanation})
            continue

        if op.operation == "remove_section":
            section = str(clean_changes.get("section", ""))
            if section not in ALLOWED_SECTIONS:
                continue
            has_content = bool(getattr(working, section, None))
            if has_content and not confirm_destructive:
                pending.append(
                    {
                        "operation": op.operation,
                        "changes": {"section": section},
                        "explanation": op.explanation,
                        "confirmation_prompt": f"Confirm removing the '{section}' section and its existing entries?",
                    }
                )
                continue
            setattr(working, section, "" if section == "summary" else [])
            if section in working.sectionOrder:
                working.sectionOrder = [s for s in working.sectionOrder if s != section]
            applied.append(
                {
                    "operation": op.operation,
                    "changes": {"section": section},
                    "explanation": op.explanation,
                }
            )
            continue

        if op.operation in ("delete_experience", "delete_education", "delete_project"):
            if not confirm_destructive:
                pending.append(
                    {
                        "operation": op.operation,
                        "changes": clean_changes,
                        "explanation": op.explanation,
                        "confirmation_prompt": f"Confirm deleting entry from {op.operation.replace('delete_', '')}?",
                    }
                )
                continue

        try:
            if op.operation == "update_personal_info":
                info_dict = working.personalInfo.model_dump()
                filtered = {k: v for k, v in clean_changes.items() if k in ALLOWED_PERSONAL_KEYS and isinstance(v, str)}
                info_dict.update(filtered)
                working.personalInfo = working.personalInfo.model_validate(info_dict)
                applied.append({"operation": op.operation, "changes": filtered, "explanation": op.explanation})

            elif op.operation == "update_summary":
                summary_text = str(clean_changes.get("summary", ""))
                working.summary = summary_text[:2500]
                if "summary" not in working.sectionOrder:
                    working.sectionOrder.insert(0, "summary")
                applied.append(
                    {"operation": op.operation, "changes": {"summary": working.summary}, "explanation": op.explanation}
                )

            elif op.operation == "add_experience":
                item_payload = dict(clean_changes)
                item_payload.setdefault("id", f"exp_{uuid.uuid4().hex[:8]}")
                item = ExperienceItem.model_validate(item_payload)
                working.experience.append(item)
                applied.append({"operation": op.operation, "changes": item.model_dump(), "explanation": op.explanation})

            elif op.operation == "update_experience":
                target_id = clean_changes.get("id")
                idx = next((i for i, e in enumerate(working.experience) if e.id == target_id), None)
                if idx is None and working.experience and isinstance(clean_changes.get("index"), int):
                    cand = clean_changes["index"]
                    if 0 <= cand < len(working.experience):
                        idx = cand
                if idx is not None:
                    merged = working.experience[idx].model_dump()
                    for k, v in clean_changes.items():
                        if k != "index" and k in merged:
                            merged[k] = v
                    working.experience[idx] = ExperienceItem.model_validate(merged)
                    applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "delete_experience":
                target_id = clean_changes.get("id")
                working.experience = [e for e in working.experience if e.id != target_id]
                applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "add_education":
                item_payload = dict(clean_changes)
                item_payload.setdefault("id", f"edu_{uuid.uuid4().hex[:8]}")
                item = EducationItem.model_validate(item_payload)
                working.education.append(item)
                applied.append({"operation": op.operation, "changes": item.model_dump(), "explanation": op.explanation})

            elif op.operation == "update_education":
                target_id = clean_changes.get("id")
                idx = next((i for i, e in enumerate(working.education) if e.id == target_id), None)
                if idx is not None:
                    merged = working.education[idx].model_dump()
                    merged.update({k: v for k, v in clean_changes.items() if k in merged})
                    working.education[idx] = EducationItem.model_validate(merged)
                    applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "delete_education":
                target_id = clean_changes.get("id")
                working.education = [e for e in working.education if e.id != target_id]
                applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "add_skills":
                new_skills = [str(s).strip() for s in clean_changes.get("skills", []) if str(s).strip()]
                existing_lower = {s.lower() for s in working.skills}
                added = [s for s in new_skills if s.lower() not in existing_lower]
                working.skills.extend(added)
                if "skills" not in working.sectionOrder:
                    working.sectionOrder.append("skills")
                applied.append({"operation": op.operation, "changes": {"skills": added}, "explanation": op.explanation})

            elif op.operation == "update_skills":
                skills_list = [str(s).strip() for s in clean_changes.get("skills", []) if str(s).strip()]
                working.skills = skills_list
                applied.append(
                    {"operation": op.operation, "changes": {"skills": skills_list}, "explanation": op.explanation}
                )

            elif op.operation == "remove_skill":
                target = str(clean_changes.get("skill", "")).strip().lower()
                working.skills = [s for s in working.skills if s.lower() != target]
                applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "add_project":
                item_payload = dict(clean_changes)
                item_payload.setdefault("id", f"proj_{uuid.uuid4().hex[:8]}")
                item = ProjectItem.model_validate(item_payload)
                working.projects.append(item)
                if "projects" not in working.sectionOrder:
                    working.sectionOrder.append("projects")
                applied.append({"operation": op.operation, "changes": item.model_dump(), "explanation": op.explanation})

            elif op.operation == "update_project":
                target_id = clean_changes.get("id")
                idx = next((i for i, p in enumerate(working.projects) if p.id == target_id), None)
                if idx is None and working.projects and isinstance(clean_changes.get("index"), int):
                    cand = clean_changes["index"]
                    if 0 <= cand < len(working.projects):
                        idx = cand
                if idx is not None:
                    merged = working.projects[idx].model_dump()
                    for k, v in clean_changes.items():
                        if k != "index" and k in merged:
                            merged[k] = v
                    working.projects[idx] = ProjectItem.model_validate(merged)
                    applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "delete_project":
                target_id = clean_changes.get("id")
                working.projects = [p for p in working.projects if p.id != target_id]
                applied.append({"operation": op.operation, "changes": clean_changes, "explanation": op.explanation})

            elif op.operation == "add_certification":
                item_payload = dict(clean_changes)
                item_payload.setdefault("id", f"cert_{uuid.uuid4().hex[:8]}")
                item = CertificationItem.model_validate(item_payload)
                working.certifications.append(item)
                applied.append({"operation": op.operation, "changes": item.model_dump(), "explanation": op.explanation})

            elif op.operation == "add_achievement":
                text = str(clean_changes.get("achievement", "")).strip()
                if text:
                    working.achievements.append(text)
                    if "achievements" not in working.sectionOrder:
                        working.sectionOrder.append("achievements")
                    applied.append(
                        {"operation": op.operation, "changes": {"achievement": text}, "explanation": op.explanation}
                    )

            elif op.operation == "add_language":
                text = str(clean_changes.get("language", "")).strip()
                if text:
                    working.languages.append(text)
                    if "languages" not in working.sectionOrder:
                        working.sectionOrder.append("languages")
                    applied.append(
                        {"operation": op.operation, "changes": {"language": text}, "explanation": op.explanation}
                    )

            elif op.operation == "reorder_sections":
                raw_order = clean_changes.get("sectionOrder", [])
                filtered_order: list[SectionKey] = []
                for sec in raw_order:
                    if sec in ALLOWED_SECTIONS and sec not in filtered_order:
                        filtered_order.append(sec)  # type: ignore[arg-type]
                for existing_sec in working.sectionOrder:
                    if existing_sec not in filtered_order:
                        filtered_order.append(existing_sec)
                working.sectionOrder = filtered_order
                applied.append(
                    {
                        "operation": op.operation,
                        "changes": {"sectionOrder": filtered_order},
                        "explanation": op.explanation,
                    }
                )

            elif op.operation == "restore_section":
                section = str(clean_changes.get("section", ""))
                if section in ALLOWED_SECTIONS and section not in working.sectionOrder:
                    working.sectionOrder.append(section)  # type: ignore[arg-type]
                    applied.append(
                        {"operation": op.operation, "changes": {"section": section}, "explanation": op.explanation}
                    )

            elif op.operation == "update_layout":
                filtered_layout = {k: v for k, v in clean_changes.items() if k in ALLOWED_LAYOUT_KEYS}
                if filtered_layout:
                    merged_layout = working.layout.model_dump()
                    merged_layout.update(filtered_layout)
                    working.layout = ResumeLayout.model_validate(merged_layout)
                    applied.append(
                        {"operation": op.operation, "changes": filtered_layout, "explanation": op.explanation}
                    )

            elif op.operation == "fit_to_one_page":
                merged_layout = working.layout.model_dump()
                merged_layout["margin"] = max(10.0, min(float(merged_layout["margin"]), 13.0))
                merged_layout["sectionSpacing"] = max(6.0, min(float(merged_layout["sectionSpacing"]), 8.0))
                merged_layout["paragraphSpacing"] = max(3.0, min(float(merged_layout["paragraphSpacing"]), 4.0))
                merged_layout["lineSpacing"] = max(1.12, min(float(merged_layout["lineSpacing"]), 1.18))
                merged_layout["fontSize"] = max(8.8, min(float(merged_layout["fontSize"]), 9.5))
                merged_layout["headingSize"] = max(11.0, min(float(merged_layout["headingSize"]), 12.0))
                merged_layout["nameSize"] = max(20.0, min(float(merged_layout["nameSize"]), 23.0))
                working.layout = ResumeLayout.model_validate(merged_layout)
                applied.append(
                    {
                        "operation": op.operation,
                        "changes": {k: merged_layout[k] for k in ("margin", "sectionSpacing", "lineSpacing", "fontSize")},
                        "explanation": op.explanation,
                    }
                )

        except ValidationError:
            # Skip invalid AI operation safely rather than corrupting ResumeData
            continue

    validated_final = ResumeData.model_validate(working.model_dump())
    return validated_final, applied, pending
