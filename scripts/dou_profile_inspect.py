"""Read-only: dump the DOU candidate profile page for inspection."""

import asyncio
import os
from pathlib import Path


async def main() -> None:
    from playwright.async_api import async_playwright

    profile_dir = Path(os.getenv("DOU_BROWSER_PROFILE_DIR", ".runtime/dou-playwright-profile")).expanduser().resolve()

    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=True,
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://dou.ua/edit-profile/", wait_until="networkidle")
        print("URL:", page.url)
        for name in ["specialization", "english_level", "exp_level", "language"]:
            opts = await page.eval_on_selector_all(
                f"select[name='{name}'] option",
                "els => els.map(e => [e.value, e.innerText.trim()])",
            )
            print(name, opts)
        industries = await page.eval_on_selector_all(
            "input[name='industries']",
            """els => els.map(e => {
                const label = e.closest('label') || document.querySelector(`label[for="${e.id}"]`);
                return [e.value, label ? label.innerText.trim() : null];
            })""",
        )
        print("industries", industries)
        await context.close()


if __name__ == "__main__":
    asyncio.run(main())
