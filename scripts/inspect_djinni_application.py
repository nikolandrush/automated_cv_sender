"""Read-only inspection of the Djinni application form.

This script never clicks a submit control and never prints cookies or tokens. It
opens one job URL in the dedicated Playwright profile, opens the application
form if needed, and dumps the visible form controls so selectors can be fixed
against the real DOM.

Usage inside the app image:

    docker compose run --rm --no-deps app python scripts/inspect_djinni_application.py <job-url>
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from app.config import settings


ATTRIBUTES = ("name", "id", "type", "placeholder", "aria-label", "role", "class", "href")


async def _describe(locator) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for index in range(await locator.count()):
        element = locator.nth(index)
        try:
            data = {attribute: await element.get_attribute(attribute) for attribute in ATTRIBUTES}
            data["tag"] = await element.evaluate("(el) => el.tagName.toLowerCase()")
            data["visible"] = await element.is_visible()
            data["text"] = " ".join((await element.inner_text()).split())[:120]
            result.append(data)
        except Exception as exc:  # noqa: BLE001 - diagnostic tool
            result.append({"error": str(exc)})
    return result


async def inspect(job_url: str) -> dict[str, object]:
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
        await page.mouse.wheel(0, 4000)
        await page.wait_for_timeout(1000)

        report: dict[str, object] = {
            "requested_url": job_url,
            "final_url": page.url,
            "title": await page.title(),
            "login_redirect": "/login" in page.url.casefold() or "/auth" in page.url.casefold(),
            "frames": [frame.url for frame in page.frames],
        }

        opener = page.get_by_text("Відгукнутися", exact=False).first
        report["apply_opener_count"] = await opener.count()
        if await opener.count() and await opener.is_visible():
            await opener.click()
            await page.wait_for_timeout(1000)
            report["opened_form"] = True
        else:
            report["opened_form"] = False

        report["links"] = await _describe(page.locator("a[href]"))
        body_text = " ".join((await page.locator("body").inner_text()).split())
        report["body_excerpt"] = body_text[:1500]
        report["markers"] = {
            phrase: body_text.casefold().count(phrase.casefold())
            for phrase in ("Відгукнутися", "відгук", "вже відгук", "неактуальн", "закрит", "closed", "expired", "apply", "резюме", "CV")
        }

        if not report["opened_form"]:
            await page.goto(job_url.rstrip("/") + "/?show_form=1", wait_until="domcontentloaded")
            await page.wait_for_load_state("networkidle")
            await page.wait_for_timeout(1000)
            report["show_form_url"] = page.url
            report["show_form_textareas"] = await _describe(page.locator("textarea"))
            report["show_form_selects"] = await _describe(page.locator("select"))
            report["show_form_file_inputs"] = await _describe(page.locator("input[type=file]"))
            report["show_form_buttons"] = await _describe(page.locator("button, input[type=submit]"))
            report["show_form_body_excerpt"] = " ".join((await page.locator("body").inner_text()).split())[:1000]

        report["final_url_after_open"] = page.url
        report["forms"] = []
        forms = page.locator("form")
        for index in range(await forms.count()):
            form = forms.nth(index)
            report["forms"].append({
                "index": index,
                "action": await form.get_attribute("action"),
                "method": await form.get_attribute("method"),
                "visible": await form.is_visible(),
                "textareas": await _describe(form.locator("textarea")),
                "selects": await _describe(form.locator("select")),
                "file_inputs": await _describe(form.locator("input[type=file]")),
                "buttons": await _describe(form.locator("button, input[type=submit]")),
            })

        report["page_textareas"] = await _describe(page.locator("textarea"))
        report["page_contenteditable"] = await _describe(page.locator("[contenteditable=true]"))
        report["page_selects"] = await _describe(page.locator("select"))
        report["page_file_inputs"] = await _describe(page.locator("input[type=file]"))
        report["page_buttons"] = await _describe(page.locator("button, input[type=submit]"))
        html_out = os.environ.get("INSPECT_HTML_OUT")
        if html_out:
            Path(html_out).write_text(await page.content())
        await context.close()
        return report


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: inspect_djinni_application.py <job-url>", file=sys.stderr)
        return 2
    report = asyncio.run(inspect(sys.argv[1]))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
