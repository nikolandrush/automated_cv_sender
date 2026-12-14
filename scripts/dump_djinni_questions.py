"""Dump Djinni application-form questions with field metadata (read-only)."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from app.config import settings


async def dump(job_url: str) -> dict:
    from playwright.async_api import async_playwright

    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=settings.djinni_browser_profile_dir,
            headless=settings.djinni_browser_headless,
        )
        context.set_default_timeout(settings.djinni_browser_timeout_seconds * 1000)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(job_url, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle")
        await page.mouse.wheel(0, 5000)
        await page.wait_for_timeout(800)

        opener = page.get_by_text("Відгукнутися", exact=False).first
        opened = False
        if await opener.count() and await opener.is_visible():
            await opener.click()
            await page.wait_for_timeout(800)
            opened = True
        forms = page.locator("form#apply_form")
        report = {"url": job_url, "final_url": page.url, "opened": opened, "apply_form": await forms.count() > 0, "fields": []}
        html_dir = os.environ.get("DUMP_HTML_DIR")
        if html_dir:
            Path(html_dir).mkdir(parents=True, exist_ok=True)
            (Path(html_dir) / f"form_{abs(hash(job_url))}.html").write_text(await page.content())
        if await forms.count():
            form = forms.first
            fields = form.locator("input, textarea, select")
            for index in range(await fields.count()):
                field = fields.nth(index)
                try:
                    tag = await field.evaluate("(el) => el.tagName.toLowerCase()")
                    name = await field.get_attribute("name")
                    field_type = await field.get_attribute("type")
                    required = await field.get_attribute("required")
                    label = await field.evaluate(
                        """(el) => {
                            const explicit = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
                            const own = explicit || el.closest('label');
                            const group = el.closest('.form-group, .mb-3, .question, li');
                            const candidates = [own, group];
                            for (const node of candidates) {
                                if (node) {
                                    const text = (node.innerText || '').trim();
                                    if (text) return text;
                                }
                            }
                            return '';
                        }"""
                    )
                    options = []
                    if tag == "select":
                        option_nodes = field.locator("option")
                        for opt_index in range(await option_nodes.count()):
                            options.append(await option_nodes.nth(opt_index).inner_text())
                    report["fields"].append({
                        "tag": tag,
                        "name": name,
                        "type": field_type,
                        "required": required is not None,
                        "label": " ".join((label or "").split())[:500],
                        "options": options,
                        "visible": await field.is_visible(),
                    })
                except Exception as exc:  # noqa: BLE001 - diagnostic
                    report["fields"].append({"error": str(exc)})
        await context.close()
        return report


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: dump_djinni_questions.py <job-url> [...]", file=sys.stderr)
        return 2
    for url in sys.argv[1:]:
        print(json.dumps(asyncio.run(dump(url)), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
