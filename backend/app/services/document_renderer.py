"""HTML/CSS resume renderer mirroring the 5 React templates for faithful A4 PDF export."""

import html
from typing import Any

from app.schemas import ResumeData

FONT_STACKS = {
    "Inter": "'Inter', 'Liberation Sans', 'DejaVu Sans', Arial, sans-serif",
    "Georgia": "Georgia, 'Liberation Serif', 'DejaVu Serif', serif",
    "Merriweather": "'Merriweather', Georgia, 'Liberation Serif', serif",
    "JetBrains Mono": "'JetBrains Mono', 'DejaVu Sans Mono', monospace",
    "Plus Jakarta Sans": "'Plus Jakarta Sans', 'Inter', 'DejaVu Sans', sans-serif",
}

SIDEBAR_ELIGIBLE_SECTIONS = {"skills", "education", "certifications", "languages", "achievements"}


def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def _render_bullets(bullets: list[str], bullet_style: str) -> str:
    clean = [b.strip() for b in bullets if b.strip()]
    if not clean:
        return ""
    list_style = {
        "disc": "disc",
        "dash": "none",
        "square": "square",
        "none": "none",
    }.get(bullet_style, "disc")
    items = []
    for bullet in clean:
        prefix = "– " if bullet_style == "dash" else ""
        items.append(f"<li>{prefix}{esc(bullet)}</li>")
    return f'<ul class="bullets" style="list-style-type:{list_style};padding-left:{0 if list_style=="none" else 16}px;">{"".join(items)}</ul>'


def _render_section_block(resume: ResumeData, section_key: str) -> str:
    layout = resume.layout
    title_map = {
        "summary": "Professional Summary",
        "experience": "Experience",
        "skills": "Skills",
        "projects": "Projects",
        "education": "Education",
        "certifications": "Certifications",
        "achievements": "Achievements",
        "languages": "Languages",
    }
    heading_text = title_map.get(section_key, section_key.title())

    content_html = ""
    if section_key == "summary" and resume.summary.strip():
        content_html = f'<p class="summary-text">{esc(resume.summary)}</p>'
    elif section_key == "experience" and resume.experience:
        entries = []
        for exp in resume.experience:
            date_str = f"{esc(exp.startDate)} – {'Present' if exp.current else esc(exp.endDate)}".strip(" –")
            meta_parts = [p for p in [esc(exp.company), esc(exp.location)] if p]
            entries.append(
                f"""
                <div class="entry">
                  <div class="entry-head">
                    <div>
                      <div class="entry-title">{esc(exp.role)}</div>
                      <div class="entry-sub">{" · ".join(meta_parts)}</div>
                    </div>
                    <div class="entry-date">{date_str}</div>
                  </div>
                  {_render_bullets(exp.bullets, layout.bulletStyle)}
                </div>
                """
            )
        content_html = "".join(entries)
    elif section_key == "projects" and resume.projects:
        entries = []
        for proj in resume.projects:
            tech_line = ", ".join(esc(t) for t in proj.technologies)
            entries.append(
                f"""
                <div class="entry">
                  <div class="entry-head">
                    <div>
                      <div class="entry-title">{esc(proj.name)}{f" — {esc(proj.role)}" if proj.role else ""}</div>
                      {f'<div class="entry-sub">{tech_line}</div>' if tech_line else ""}
                    </div>
                    {f'<div class="entry-date">{esc(proj.url)}</div>' if proj.url else ""}
                  </div>
                  {f'<p class="body-para">{esc(proj.description)}</p>' if proj.description else ""}
                  {_render_bullets(proj.bullets, layout.bulletStyle)}
                </div>
                """
            )
        content_html = "".join(entries)
    elif section_key == "skills" and resume.skills:
        if layout.template == "technical":
            chips = "".join(f'<span class="skill-chip">{esc(s)}</span>' for s in resume.skills)
            content_html = f'<div class="skill-chips">{chips}</div>'
        else:
            content_html = f'<p class="body-para">{", ".join(esc(s) for s in resume.skills)}</p>'
    elif section_key == "education" and resume.education:
        entries = []
        for edu in resume.education:
            date_str = f"{esc(edu.startDate)} – {esc(edu.endDate)}".strip(" –")
            degree_line = f"{esc(edu.degree)}{f' in {esc(edu.fieldOfStudy)}' if edu.fieldOfStudy else ''}"
            entries.append(
                f"""
                <div class="entry">
                  <div class="entry-head">
                    <div>
                      <div class="entry-title">{degree_line}</div>
                      <div class="entry-sub">{esc(edu.institution)}{f' · GPA: {esc(edu.gpa)}' if edu.gpa else ''}</div>
                    </div>
                    <div class="entry-date">{date_str}</div>
                  </div>
                </div>
                """
            )
        content_html = "".join(entries)
    elif section_key == "certifications" and resume.certifications:
        entries = []
        for cert in resume.certifications:
            entries.append(
                f'<div class="entry-compact"><strong>{esc(cert.name)}</strong>'
                f'{f" — {esc(cert.issuer)}" if cert.issuer else ""}'
                f'{f" ({esc(cert.date)})" if cert.date else ""}</div>'
            )
        content_html = "".join(entries)
    elif section_key == "achievements" and resume.achievements:
        content_html = _render_bullets(resume.achievements, layout.bulletStyle)
    elif section_key == "languages" and resume.languages:
        content_html = f'<p class="body-para">{", ".join(esc(lang) for lang in resume.languages)}</p>'

    if not content_html:
        return ""

    return f"""
    <section class="resume-section">
      <h2 class="section-heading style-{esc(layout.headingStyle)}">{esc(heading_text)}</h2>
      {content_html}
    </section>
    """


def render_resume_html(resume: ResumeData) -> str:
    """Render complete A4-styled HTML document matching the selected template and layout."""
    layout = resume.layout
    info = resume.personalInfo
    font_css = FONT_STACKS.get(layout.fontFamily, FONT_STACKS["Inter"])

    contact_parts = [
        esc(v)
        for v in [
            info.email,
            info.phone,
            info.location,
            info.linkedin,
            info.portfolio,
        ]
        if v and str(v).strip()
    ]
    contact_html = " <span class='sep'>•</span> ".join(contact_parts)

    header_class = f"doc-header tpl-{esc(layout.template)} align-{esc(layout.alignment)}"
    header_html = f"""
    <header class="{header_class}">
      <h1 class="candidate-name">{esc(info.fullName or 'Your Name')}</h1>
      {f'<div class="candidate-title">{esc(info.jobTitle)}</div>' if info.jobTitle else ''}
      {f'<div class="contact-row">{contact_html}</div>' if contact_html else ''}
    </header>
    """

    if layout.columns == 2:
        left_blocks = []
        right_blocks = []
        for sec in resume.sectionOrder:
            rendered = _render_section_block(resume, sec)
            if not rendered:
                continue
            if sec in SIDEBAR_ELIGIBLE_SECTIONS:
                left_blocks.append(rendered)
            else:
                right_blocks.append(rendered)
        body_html = f"""
        <div class="two-col-grid tpl-{esc(layout.template)}">
          <aside class="col-sidebar">{"".join(left_blocks)}</aside>
          <main class="col-main">{"".join(right_blocks)}</main>
        </div>
        """
    else:
        blocks = [_render_section_block(resume, sec) for sec in resume.sectionOrder]
        body_html = f'<div class="one-col-flow">{"".join(blocks)}</div>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{esc(info.fullName or 'Resume')} - ResumeDxAI</title>
  <style>
    @page {{
      size: A4;
      margin: {layout.margin}mm;
    }}
    * {{
      box-sizing: border-box;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    html, body {{
      margin: 0;
      padding: 0;
      background: #ffffff;
      color: #0f172a;
      font-family: {font_css};
      font-size: {layout.fontSize}pt;
      line-height: {layout.lineSpacing};
    }}
    .page-root {{
      width: 100%;
    }}
    .doc-header {{
      margin-bottom: {layout.sectionSpacing + 2}pt;
      padding-bottom: 8pt;
      border-bottom: 1.5pt solid {layout.primaryColor};
    }}
    .doc-header.tpl-executive {{
      background: {layout.primaryColor};
      color: #ffffff;
      padding: 14pt 16pt;
      border-bottom: none;
      border-radius: 4pt;
    }}
    .doc-header.tpl-executive .candidate-title,
    .doc-header.tpl-executive .contact-row {{
      color: rgba(255, 255, 255, 0.9);
    }}
    .doc-header.tpl-corporate {{
      border-bottom: 2pt double {layout.primaryColor};
    }}
    .doc-header.align-center {{ text-align: center; }}
    .doc-header.align-right {{ text-align: right; }}
    .doc-header.align-left {{ text-align: left; }}
    .candidate-name {{
      margin: 0;
      font-size: {layout.nameSize}pt;
      line-height: 1.15;
      font-weight: 700;
      letter-spacing: -0.02em;
    }}
    .candidate-title {{
      margin-top: 3pt;
      font-size: {layout.fontSize + 2}pt;
      font-weight: 600;
      color: {layout.primaryColor};
    }}
    .contact-row {{
      margin-top: 5pt;
      font-size: {max(8.0, layout.fontSize - 1.0)}pt;
      color: #475569;
    }}
    .sep {{ margin: 0 4pt; opacity: 0.6; }}
    .two-col-grid {{
      display: grid;
      grid-template-columns: 34% 66%;
      gap: 16pt;
      align-items: start;
    }}
    .col-sidebar {{
      background: #f8fafc;
      padding: 10pt;
      border-radius: 4pt;
      border-left: 2.5pt solid {layout.primaryColor};
    }}
    .resume-section {{
      margin-bottom: {layout.sectionSpacing}pt;
    }}
    .section-heading {{
      margin: 0 0 {layout.paragraphSpacing}pt 0;
      font-size: {layout.headingSize}pt;
      font-weight: 700;
      color: {layout.primaryColor};
      break-after: avoid;
      page-break-after: avoid;
    }}
    .section-heading.style-uppercase {{
      text-transform: uppercase;
      letter-spacing: 0.06em;
      border-bottom: 1pt solid #cbd5e1;
      padding-bottom: 2pt;
    }}
    .section-heading.style-underline {{
      border-bottom: 1.25pt solid {layout.primaryColor};
      padding-bottom: 2pt;
    }}
    .section-heading.style-accent-bar {{
      border-left: 3pt solid {layout.primaryColor};
      padding-left: 6pt;
    }}
    .entry {{
      margin-bottom: {layout.paragraphSpacing + 2}pt;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .entry-compact {{
      margin-bottom: {layout.paragraphSpacing}pt;
    }}
    .entry-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8pt;
    }}
    .entry-title {{
      font-weight: 700;
      color: #0f172a;
    }}
    .entry-sub {{
      color: #475569;
      font-size: {max(8.0, layout.fontSize - 0.5)}pt;
    }}
    .entry-date {{
      color: #475569;
      font-size: {max(8.0, layout.fontSize - 0.5)}pt;
      white-space: nowrap;
    }}
    .summary-text, .body-para {{
      margin: 0 0 {layout.paragraphSpacing}pt 0;
      color: #1e293b;
    }}
    .bullets {{
      margin: 3pt 0 0 0;
      color: #1e293b;
    }}
    .bullets li {{
      margin-bottom: 2pt;
    }}
    .skill-chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 4pt;
    }}
    .skill-chip {{
      display: inline-block;
      padding: 2pt 6pt;
      font-size: {max(7.5, layout.fontSize - 1.0)}pt;
      background: #f1f5f9;
      border: 0.75pt solid #cbd5e1;
      border-radius: 3pt;
      color: #0f172a;
    }}
  </style>
</head>
<body>
  <div class="page-root">
    {header_html}
    {body_html}
  </div>
</body>
</html>
"""
