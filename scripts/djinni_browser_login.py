"""Open the dedicated visible Djinni Playwright profile for manual login."""

import asyncio
import os

from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig


async def main() -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(
        profile_dir=os.getenv("DJINNI_BROWSER_PROFILE_DIR", ".runtime/djinni-playwright-profile"),
        base_url=os.getenv("DJINNI_BROWSER_BASE_URL", "https://djinni.co"),
        headless=False,
    ))
    await adapter.start()
    try:
        context = adapter._require_context()
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(f"{adapter.config.base_url.rstrip('/')}/my/dashboard/", wait_until="domcontentloaded")
        print("Djinni browser opened. Complete login in the visible window, then press Enter here.")
        await asyncio.to_thread(input)
        print({"authenticated": await adapter.check_authentication(), "profile_url": page.url})
    finally:
        await adapter.close()


if __name__ == "__main__":
    asyncio.run(main())
