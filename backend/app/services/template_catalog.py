"""Five canonical resume templates and starter sample resume payload."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Template
from app.schemas import ResumeData

TEMPLATES_CATALOG: list[dict[str, Any]] = [
    {
        "id": "modern",
        "name": "Modern Minimal",
        "description": "Clean contemporary hierarchy with crisp spacing and subtle accent highlights.",
        "is_premium": False,
        "sort_order": 1,
        "default_layout": {
            "template": "modern",
            "columns": 1,
            "fontFamily": "Inter",
            "fontSize": 10.0,
            "headingSize": 13.0,
            "nameSize": 26.0,
            "alignment": "left",
            "primaryColor": "#2563EB",
            "margin": 18.0,
            "sectionSpacing": 12.0,
            "paragraphSpacing": 6.0,
            "lineSpacing": 1.35,
            "headingStyle": "accent-bar",
            "bulletStyle": "disc",
        },
        "preview_config": {"accent": "#2563EB", "badge": "Popular", "atsSafe": True},
    },
    {
        "id": "corporate",
        "name": "Professional Corporate",
        "description": "Authoritative, ATS-classic structure built for consulting, finance, and enterprise roles.",
        "is_premium": False,
        "sort_order": 2,
        "default_layout": {
            "template": "corporate",
            "columns": 1,
            "fontFamily": "Georgia",
            "fontSize": 10.0,
            "headingSize": 13.0,
            "nameSize": 24.0,
            "alignment": "center",
            "primaryColor": "#1E293B",
            "margin": 20.0,
            "sectionSpacing": 12.0,
            "paragraphSpacing": 5.0,
            "lineSpacing": 1.32,
            "headingStyle": "underline",
            "bulletStyle": "disc",
        },
        "preview_config": {"accent": "#1E293B", "badge": "ATS Classic", "atsSafe": True},
    },
    {
        "id": "executive",
        "name": "Executive",
        "description": "High-impact leadership presentation with bold header presence and refined whitespace.",
        "is_premium": True,
        "sort_order": 3,
        "default_layout": {
            "template": "executive",
            "columns": 1,
            "fontFamily": "Merriweather",
            "fontSize": 10.0,
            "headingSize": 14.0,
            "nameSize": 28.0,
            "alignment": "left",
            "primaryColor": "#0F172A",
            "margin": 20.0,
            "sectionSpacing": 14.0,
            "paragraphSpacing": 6.0,
            "lineSpacing": 1.38,
            "headingStyle": "uppercase",
            "bulletStyle": "dash",
        },
        "preview_config": {"accent": "#0F172A", "badge": "Leadership", "atsSafe": True},
    },
    {
        "id": "technical",
        "name": "Technical / Developer",
        "description": "Information-dense layout showcasing engineering projects, stacks, and measurable impact.",
        "is_premium": False,
        "sort_order": 4,
        "default_layout": {
            "template": "technical",
            "columns": 1,
            "fontFamily": "JetBrains Mono",
            "fontSize": 9.5,
            "headingSize": 12.5,
            "nameSize": 24.0,
            "alignment": "left",
            "primaryColor": "#0284C7",
            "margin": 16.0,
            "sectionSpacing": 10.0,
            "paragraphSpacing": 5.0,
            "lineSpacing": 1.28,
            "headingStyle": "bold",
            "bulletStyle": "square",
        },
        "preview_config": {"accent": "#0284C7", "badge": "Engineering", "atsSafe": True},
    },
    {
        "id": "creative",
        "name": "Creative Modern",
        "description": "Balanced editorial layout supporting two-column sidebars and vibrant accent tones.",
        "is_premium": True,
        "sort_order": 5,
        "default_layout": {
            "template": "creative",
            "columns": 2,
            "fontFamily": "Plus Jakarta Sans",
            "fontSize": 10.0,
            "headingSize": 13.0,
            "nameSize": 26.0,
            "alignment": "left",
            "primaryColor": "#EA580C",
            "margin": 16.0,
            "sectionSpacing": 12.0,
            "paragraphSpacing": 6.0,
            "lineSpacing": 1.35,
            "headingStyle": "accent-bar",
            "bulletStyle": "disc",
        },
        "preview_config": {"accent": "#EA580C", "badge": "2-Column", "atsSafe": True},
    },
]


def get_template_definition(template_id: str) -> dict[str, Any]:
    for tpl in TEMPLATES_CATALOG:
        if tpl["id"] == template_id:
            return tpl
    return TEMPLATES_CATALOG[0]


def build_default_resume_data(template_id: str = "modern", full_name: str = "") -> ResumeData:
    """Create a clean starter ResumeData document without inventing fake credentials."""
    tpl = get_template_definition(template_id)
    layout = dict(tpl["default_layout"])
    return ResumeData.model_validate(
        {
            "personalInfo": {
                "fullName": full_name or "Your Name",
                "jobTitle": "",
                "email": "",
                "phone": "",
                "location": "",
                "linkedin": "",
                "portfolio": "",
            },
            "summary": "",
            "experience": [],
            "education": [],
            "skills": [],
            "projects": [],
            "certifications": [],
            "achievements": [],
            "languages": [],
            "layout": layout,
            "sectionOrder": [
                "summary",
                "experience",
                "skills",
                "projects",
                "education",
                "certifications",
            ],
        }
    )


async def seed_templates(db: AsyncSession) -> None:
    """Upsert canonical templates idempotently."""
    existing = {row.id: row for row in (await db.execute(select(Template))).scalars().all()}
    changed = False
    for item in TEMPLATES_CATALOG:
        row = existing.get(item["id"])
        if row is None:
            db.add(Template(**item))
            changed = True
        else:
            row.name = item["name"]
            row.description = item["description"]
            row.default_layout = item["default_layout"]
            row.preview_config = item["preview_config"]
            row.is_premium = item["is_premium"]
            row.sort_order = item["sort_order"]
            changed = True
    if changed:
        await db.commit()
