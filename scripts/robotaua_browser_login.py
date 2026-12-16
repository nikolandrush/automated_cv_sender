"""Open a dedicated visible robota.ua Playwright profile for manual login.

robota.ua sits behind a Cloudflare Turnstile check that must be completed by
a human in this visible window; automated completion is never attempted.
This profile is independent from the other sources' browser profiles and
never touches the user's main Chrome profile.
"""

import asyncio
import os
from pathlib import Path

DONE_SENTINEL = Path(os.getenv("ROBOTAUA_LOGIN_DONE_SENTINEL", ".runtime/robotaua-login-done"))


async def main() -> None:
    from playwright.async_api import async_playwright

    profile_dir = Path(os.getenv("ROBOTAUA_BROWSER_PROFILE_DIR", ".runtime/robotaua-playwright-profile")).expanduser().resolve()
    profile_dir.mkdir(parents=True, exist_ok=True)
    DONE_SENTINEL.unlink(missing_ok=True)

    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://robota.ua/", wait_until="domcontentloaded")
        print("robota.ua browser opened. Solve the Cloudflare check and log in in the visible window, "
              f"then create the sentinel file ({DONE_SENTINEL}) to continue.", flush=True)
        while not DONE_SENTINEL.exists():
            await asyncio.sleep(1)
        print({"url": page.url, "title": await page.title()}, flush=True)
        await context.close()
        DONE_SENTINEL.unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
