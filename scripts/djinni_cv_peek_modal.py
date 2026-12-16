"""Read-only: open the Djinni CV delete-confirmation modal for one CV and dump
its HTML, WITHOUT clicking the final confirm button. No data is deleted.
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
        trigger = page.locator(f"a[hx-get*='cv/delete/{cv_file_id}/confirm']")
        await trigger.click()
        await page.wait_for_timeout(600)
        modal = page.locator("#cv_delete_modal")
        print(await modal.inner_html())
    finally:
        await adapter.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1])) or 0)
