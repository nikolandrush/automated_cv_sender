from __future__ import annotations
import asyncio, re, sys
from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig

async def main() -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(headless=True))
    await adapter.start()
    try:
        page = await adapter._page(f"{adapter.config.base_url}/my/inbox/")
        await page.wait_for_timeout(1000)
        html = await page.content()
        ids = re.findall(r'/my/inbox/(\d+)/(?:\?action=(?:decline|archive))?', html)
        ids = sorted(set(int(i) for i in ids))
        print(f"total thread ids on this page: {len(ids)}")
        print(ids)
        # pagination?
        next_btn = page.locator("a:has-text('Далі')")
        print("next count:", await next_btn.count())
    finally:
        await adapter.close()

if __name__ == "__main__":
    sys.exit(asyncio.run(main()) or 0)
