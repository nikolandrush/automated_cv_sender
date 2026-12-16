"""Share the given CV file with the recruiter in one Djinni inbox thread.

Confirmed action: opens the "Поділитись" resume form in a thread, selects the
given CV by its displayed filename, and submits (Оновити / share_cv).
"""

from __future__ import annotations

import asyncio
import sys

from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig


async def main(thread_id: str, cv_filename: str) -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(headless=True))
    await adapter.start()
    try:
        page = await adapter._page(f"{adapter.config.base_url}/my/inbox/{thread_id}/")
        await page.wait_for_timeout(600)
        already_shared = await page.locator("text=Ви не поділились резюме").count() == 0
        share_btn = page.locator("text=Поділитись").first
        if await share_btn.count():
            await share_btn.click()
            await page.wait_for_timeout(500)

        select = page.locator("select[name='cv_file_upload_id']")
        option = select.locator(f"option[data-cv-name='{cv_filename}']")
        if not await option.count():
            print(f"[{thread_id}] CV option '{cv_filename}' not found, aborting")
            return
        value = await option.get_attribute("value")
        await select.select_option(value=value)
        await page.wait_for_timeout(200)

        submit = page.locator("button[name='share_cv']")
        if not await submit.count():
            print(f"[{thread_id}] submit button not found, aborting")
            return
        await submit.click()
        await page.wait_for_timeout(1200)
        still_unshared = await page.locator("text=Ви не поділились резюме").count()
        print(f"[{thread_id}] shared {cv_filename}; was_already_shared_before={already_shared}; still_unshared_after={bool(still_unshared)}")
    finally:
        await adapter.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1], sys.argv[2])) or 0)
