"""Read-only inspection of Djinni's CV management page.

Never modifies anything. Dumps candidate URLs and the raw text/HTML around
upload/delete controls so the real selectors can be confirmed before any
delete/upload automation is written.
"""

from __future__ import annotations

import asyncio
import sys

from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig


CANDIDATE_URLS = [
    "/my/account/",
]


async def main() -> None:
    adapter = DjinniBrowserAdapter(DjinniBrowserConfig(headless=True))
    await adapter.start()
    try:
        for path in CANDIDATE_URLS:
            try:
                page = await adapter._page(f"{adapter.config.base_url}{path}")
            except Exception as exc:  # noqa: BLE001
                print(f"=== {path} -> ERROR {exc}")
                continue
            print(f"=== {path} -> {page.url} | title={(await page.title())!r}")
            body = (await page.locator('body').inner_text())[:500]
            print(f"  body[:500]={body!r}")
            links = page.locator("a[href*='cv'], a[href*='resume'], a[href*='résumé']")
            for index in range(await links.count()):
                link = links.nth(index)
                text = (await link.text_content() or "").strip()
                href = await link.get_attribute("href")
                if text or href:
                    print(f"  link: {text!r} -> {href}")
            html = await page.content()
            with open("/tmp/djinni_account.html", "w") as f:
                f.write(html)
            print("  saved HTML to /tmp/djinni_account.html")
            uploads = page.locator("input[type=file]")
            print(f"  file inputs: {await uploads.count()}")
            for index in range(await uploads.count()):
                upload = uploads.nth(index)
                print(f"    name={await upload.get_attribute('name')} id={await upload.get_attribute('id')} accept={await upload.get_attribute('accept')}")
            delete_buttons = page.locator("text=/видалити|удалить|delete|remove/i")
            print(f"  delete-like controls: {await delete_buttons.count()}")
            nav_links = page.locator("a")
            print("  nav links containing резюме/контакти:")
            for index in range(await nav_links.count()):
                link = nav_links.nth(index)
                text = (await link.text_content() or "").strip()
                if "резюме" in text.casefold() or "контакт" in text.casefold():
                    print(f"    {text!r} -> {await link.get_attribute('href')}")
    finally:
        await adapter.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()) or 0)
