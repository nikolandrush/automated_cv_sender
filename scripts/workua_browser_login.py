"""Open a dedicated visible work.ua Playwright profile for manual login.

This is independent from the Djinni, DOU and Work at a Startup browser
profiles and never touches the user's main Chrome profile.
"""

import asyncio
import os
from pathlib import Path

DONE_SENTINEL = Path(os.getenv("WORKUA_LOGIN_DONE_SENTINEL", ".runtime/workua-login-done"))


async def main() -> None:
    from playwright.async_api import async_playwright

    profile_dir = Path(os.getenv("WORKUA_BROWSER_PROFILE_DIR", ".runtime/workua-playwright-profile")).expanduser().resolve()
    profile_dir.mkdir(parents=True, exist_ok=True)
    DONE_SENTINEL.unlink(missing_ok=True)

    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.work.ua/", wait_until="domcontentloaded")
        print("work.ua browser opened. Log in in the visible window, then create the sentinel file "
              f"({DONE_SENTINEL}) to continue.", flush=True)
        while not DONE_SENTINEL.exists():
            await asyncio.sleep(1)
        print({"url": page.url, "title": await page.title()}, flush=True)
        await context.close()
        DONE_SENTINEL.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
