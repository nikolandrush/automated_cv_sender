"""Fill (but do not submit) the DOU community profile form.

Uses the dedicated DOU Playwright profile set up by dou_browser_login.py.
Never clicks Save; a screenshot is written for review before any submission.
"""

import asyncio
import os
from pathlib import Path

FIELDS = {
    "city": "Харків",
    "job_title": "AI Engineer / GenAI Developer / ML Engineer",
    "workplace": "ExpoPlatform",
    "text_skills": (
        "Python, SQL, PostgreSQL, FastAPI, LangChain, LangGraph, LlamaIndex, "
        "OpenAI API, Ollama, Qwen, RAG, embeddings, Qdrant, pgvector, Weaviate, Neo4j, "
        "scikit-learn, PyTorch, TensorFlow, Keras, transformers, spaCy, NLTK, "
        "Docker, Git, pandas, NumPy, Airflow, Databricks"
    ),
    "Site": "https://www.linkedin.com/in/nikolay-andrushok-30085714/",
    "description": (
        "Applied AI Engineer building NLP and LLM-powered products, retrieval systems, "
        "recommendation services, and forecasting workflows. Strongest experience covers "
        "Python, SQL/PostgreSQL, FastAPI, LangGraph, LangChain, embeddings, hybrid retrieval, "
        "local Ollama inference, and evidence-grounded AI service design."
    ),
    "telegram": "Chat_Gadyaev",
}
SELECTS = {
    "specialization": "AI/ML",
    "english_level": "Upper-Intermediate",
    "exp_level": "10.0",
}
INDUSTRIES = {"24", "5", "4"}  # Machine Learning, Data Science, Big Data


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

        for name, value in FIELDS.items():
            await page.fill(f"[name='{name}']", value)

        for name, value in SELECTS.items():
            await page.select_option(f"select[name='{name}']", value=value)

        for value in INDUSTRIES:
            await page.check(f"input[name='industries'][value='{value}']")

        checkbox = page.locator("#id_looking_for_work")
        if not await checkbox.is_checked():
            await checkbox.check()

        Path(".runtime/dou_profile_filled.png").write_bytes(await page.screenshot(full_page=True))
        if os.getenv("DOU_PROFILE_SUBMIT") == "1":
            await page.click("button:has-text('Зберегти'), input[type=submit]")
            await page.wait_for_load_state("networkidle")
            Path(".runtime/dou_profile_saved.png").write_bytes(await page.screenshot(full_page=True))
            print("Saved. Screenshot: .runtime/dou_profile_saved.png, url:", page.url)
        else:
            print("Filled (not saved). Screenshot: .runtime/dou_profile_filled.png")
        await context.close()


if __name__ == "__main__":
    asyncio.run(main())
