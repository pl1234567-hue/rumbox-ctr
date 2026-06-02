import asyncio
import json
import os
import re
from pathlib import Path
from playwright.async_api import async_playwright

CONFIGS = [
    {
        "group": "competitors",
        "input_path": "data/input/wb_competitors.txt",
        "output_dir": "assets/WB_seo_descriptions/competitors",
    },
    {
        "group": "lider",
        "input_path": "data/input/wb_lider.txt",
        "output_dir": "assets/WB_seo_descriptions/lider",
    },
]

OUT_MANIFEST = "data/manifests/wb_seo_screens_manifest.json"


def read_skus(path):
    if not os.path.exists(path):
        return []

    result = []
    seen = set()

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            value = line.strip()

            if not value:
                continue

            # Если вставлена ссылка WB — вытаскиваем SKU
            if "wildberries.ru/catalog/" in value:
                value = value.split("/catalog/")[1].split("/")[0].strip()

            # Если просто артикул
            value = re.sub(r"\D", "", value)

            if value and value not in seen:
                result.append(value)
                seen.add(value)

    return result


def clean_text(text):
    if not text:
        return ""

    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_description_from_page_text(text):
    """
    Грубое извлечение блока описания из общего текста страницы.
    Селекторы WB могут меняться, поэтому делаем запасной вариант по словам.
    """
    if not text:
        return ""

    markers_start = [
        "Описание",
        "О товаре",
    ]

    markers_end = [
        "Характеристики",
        "Состав",
        "Дополнительная информация",
        "Отзывы",
        "Вопросы",
    ]

    for start_marker in markers_start:
        start_index = text.find(start_marker)

        if start_index == -1:
            continue

        cut = text[start_index:]

        end_positions = [
            cut.find(marker)
            for marker in markers_end
            if cut.find(marker) > 20
        ]

        if end_positions:
            cut = cut[:min(end_positions)]

        return clean_text(cut)

    return ""


async def get_meta_content(page, selector):
    try:
        value = await page.locator(selector).first().get_attribute("content")
        return clean_text(value)
    except Exception:
        return ""


async def process_sku(page, sku, group, output_dir):
    url = f"https://www.wildberries.ru/catalog/{sku}/detail.aspx"

    sku_dir = Path(output_dir) / sku
    sku_dir.mkdir(parents=True, exist_ok=True)

    screenshot_path = sku_dir / "page.png"
    text_path = sku_dir / "page.txt"
    seo_path = sku_dir / "seo.json"

    print(f"\n{group} | SKU {sku}")
    print(url)

    result = {
        "group": group,
        "sku": sku,
        "url": url,
        "status": "unknown",
        "title": "",
        "meta_description": "",
        "h1": "",
        "description": "",
        "screenshot": str(screenshot_path).replace("\\", "/"),
        "page_text": str(text_path).replace("\\", "/"),
        "seo_json": str(seo_path).replace("\\", "/"),
    }

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(5000)

        # Прокрутка, чтобы страница догрузила блоки
        for _ in range(5):
            await page.mouse.wheel(0, 1200)
            await page.wait_for_timeout(1200)

        await page.screenshot(path=str(screenshot_path), full_page=True)

        title = clean_text(await page.title())
        meta_description = await get_meta_content(page, 'meta[name="description"]')

        try:
            h1 = clean_text(await page.locator("h1").first().inner_text(timeout=3000))
        except Exception:
            h1 = ""

        try:
            body_text = clean_text(await page.locator("body").inner_text(timeout=10000))
        except Exception:
            body_text = ""

        description = extract_description_from_page_text(body_text)

        with open(text_path, "w", encoding="utf-8") as file:
            file.write(body_text)

        result.update({
            "status": "ok",
            "title": title,
            "meta_description": meta_description,
            "h1": h1,
            "description": description,
        })

        with open(seo_path, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2)

        print("OK")
        print(f"title: {title[:120]}")
        print(f"h1: {h1[:120]}")
        print(f"description: {description[:160]}")

    except Exception as error:
        result["status"] = "error"
        result["error"] = str(error)

        with open(seo_path, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2)

        print(f"ERROR: {error}")

    return result


async def main():
    Path("data/manifests").mkdir(parents=True, exist_ok=True)

    all_results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized",
            ],
        )

        context = await browser.new_context(
            viewport={"width": 1440, "height": 1200},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )

        page = await context.new_page()

        for config in CONFIGS:
            group = config["group"]
            input_path = config["input_path"]
            output_dir = config["output_dir"]

            Path(output_dir).mkdir(parents=True, exist_ok=True)

            skus = read_skus(input_path)

            print("")
            print("=" * 80)
            print(f"Группа: {group}")
            print(f"Файл: {input_path}")
            print(f"SKU: {len(skus)}")
            print("=" * 80)

            for sku in skus:
                item = await process_sku(page, sku, group, output_dir)
                all_results.append(item)

        await browser.close()

    with open(OUT_MANIFEST, "w", encoding="utf-8") as file:
        json.dump(all_results, file, ensure_ascii=False, indent=2)

    print("")
    print("=" * 80)
    print(f"OK: общий manifest создан: {OUT_MANIFEST}")
    print(f"Всего карточек обработано: {len(all_results)}")
    print(f"OK: {sum(1 for x in all_results if x['status'] == 'ok')}")
    print(f"ERROR: {sum(1 for x in all_results if x['status'] == 'error')}")


if __name__ == "__main__":
    asyncio.run(main())