"""Playwright Chromium A4 PDF generation service with selectable text."""

import asyncio
import os
import shutil

from playwright.async_api import async_playwright

from app.core.logging import get_logger
from app.schemas import ResumeData
from app.services.document_renderer import render_resume_html

logger = get_logger(__name__)


async def generate_resume_pdf(resume: ResumeData) -> bytes:
    """Render structured ResumeData into an A4 multi-page PDF with selectable text."""
    html_doc = render_resume_html(resume)

    async with async_playwright() as pw:
        launch_kwargs: dict = {
            "headless": True,
            "args": ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        }
        try:
            browser = await pw.chromium.launch(**launch_kwargs)
        except Exception:
            chrome_bin = shutil.which("google-chrome-stable") or shutil.which("chromium")
            if chrome_bin and os.path.exists(chrome_bin):
                launch_kwargs["executable_path"] = chrome_bin
                browser = await pw.chromium.launch(**launch_kwargs)
            else:
                raise
        try:
            page = await browser.new_page()
            await page.set_content(html_doc, wait_until="load")
            pdf_bytes = await page.pdf(
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
            )
            return pdf_bytes
        finally:
            await asyncio.shield(browser.close())
