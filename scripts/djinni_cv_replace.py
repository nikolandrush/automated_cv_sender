"""Hard-delete an old CV file on Djinni and upload the new PDF in its place.

Confirmed destructive, run only after explicit user approval:
- old links the recruiter already received for this file will stop working
  (Djinni's own warning), the new upload gets a fresh link.
- The account caps at 5 resume files, so delete-then-upload is required.

Usage: python scripts/djinni_cv_replace.py <cv_file_id> <local_pdf_path>
"""

from __future__ import annotations

import asyncio
import sys

from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig


async def main(cv_file_id: str, local_path: str) -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(headless=True))
    await adapter.start()
    try:
        page = await adapter._page(f"{adapter.config.base_url}/my/account/")
        card = page.locator(f"#uploaded_cv_{cv_file_id}")
        old_name = (await card.locator("a.text-break-all").first.text_content() or "").strip()
        await card.locator("button[data-bs-toggle='dropdown']").click()
        await page.wait_for_timeout(200)
        await page.locator(f"a[hx-get*='cv/delete/{cv_file_id}/confirm']").click()
        await page.wait_for_timeout(500)
        confirm = page.locator(f"button[hx-delete*='cv_file_id={cv_file_id}']")
        if not await confirm.count():
            print(f"[{cv_file_id}] confirm button not found, aborting")
            return
        await confirm.click()
        await page.wait_for_timeout(800)
        print(f"[{cv_file_id}] deleted old file: {old_name}")

        page = await adapter._page(f"{adapter.config.base_url}/my/account/")
        await page.locator("a:has-text('Додати резюме')").click()
        await page.wait_for_timeout(400)
        await page.locator("#cv_file_input").set_input_files(local_path)
        await page.wait_for_timeout(500)
        await page.locator("input[name='save_changes']").click()
        await page.wait_for_timeout(2500)
        print(f"[{cv_file_id}] uploaded new file from {local_path}; result url={page.url}")
    finally:
        await adapter.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1], sys.argv[2])) or 0)
