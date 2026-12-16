"""Hard-delete one CV file from the Djinni account page.

Confirmed destructive: this follows the real UI flow (dropdown -> "Видалити
файл" -> confirm modal -> "Видалити" button) and prints the resulting page
state. Only call with a cv_file_id the caller has already reviewed.
"""

from __future__ import annotations

import asyncio
import sys

from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig


async def main(cv_file_id: str) -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(headless=True))
    await adapter.start()
    try:
        page = await adapter._page(f"{adapter.config.base_url}/my/account/")
        card = page.locator(f"#uploaded_cv_{cv_file_id}")
        await card.locator("button[data-bs-toggle='dropdown']").click()
        await page.wait_for_timeout(200)
        await page.locator(f"a[hx-get*='cv/delete/{cv_file_id}/confirm']").click()
        await page.wait_for_timeout(500)
        confirm = page.locator(f"button[hx-delete*='cv_file_id={cv_file_id}']")
        if not await confirm.count():
            print("Confirm button not found; aborting without deleting.")
            print(await page.locator("#cv_delete_modal").inner_html())
            return
        await confirm.click()
        await page.wait_for_timeout(800)
        still_present = await page.locator(f"#uploaded_cv_{cv_file_id}").count()
        print(f"cv_file_id={cv_file_id} still present after delete: {bool(still_present)}")
    finally:
        await adapter.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1])) or 0)
