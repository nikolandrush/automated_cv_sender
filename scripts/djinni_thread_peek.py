"""Read-only: inspect one Djinni inbox thread's share/reply controls."""
from __future__ import annotations
import asyncio, sys
from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig

async def main(thread_id: str) -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(headless=True))
    await adapter.start()
    try:
        page = await adapter._page(f"{adapter.config.base_url}/my/inbox/{thread_id}/")
        await page.wait_for_timeout(800)
        share_btn = page.locator("text=Поділитись").first
        if await share_btn.count():
            await share_btn.click()
            await page.wait_for_timeout(600)
            html = await page.content()
            open(f"/tmp/claude-1000/s/334885548774/scratchpad/djinni_share_{thread_id}.html", "w").write(html)
            print("share modal opened, saved")
        else:
            print("no share button found")
            print(await page.locator("body").inner_text())
    finally:
        await adapter.close()

if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1])) or 0)
