import csv
import os
import requests

CSV_PATH = "data/competitors.csv"
OUT_DIR = "assets/competitors"

MAX_IMAGES_PER_SKU = 25
MAX_BASKET = 60

os.makedirs(OUT_DIR, exist_ok=True)


def build_wb_image_url(nm_id: int, image_number: int, basket: int) -> str:
    vol = nm_id // 100000
    part = nm_id // 1000

    return (
        f"https://basket-{basket:02d}.wbbasket.ru/"
        f"vol{vol}/part{part}/{nm_id}/images/big/{image_number}.webp"
    )


def url_exists(url: str) -> bool:
    try:
        response = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        return response.status_code == 200 and len(response.content) > 1000

    except Exception:
        return False


def find_working_basket(nm_id: int):
    for basket in range(1, MAX_BASKET + 1):
        url = build_wb_image_url(nm_id, 1, basket)

        if url_exists(url):
            return basket

    return None


def download_image(url: str, filepath: str) -> bool:
    try:
        response = requests.get(
            url,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        if response.status_code != 200:
            return False

        if len(response.content) < 1000:
            return False

        with open(filepath, "wb") as file:
            file.write(response.content)

        return True

    except Exception as error:
        print(f"ERROR download: {url} | {error}")
        return False


downloaded = 0
missing = 0
no_basket = 0

with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as csv_file:
    reader = csv.DictReader(csv_file)

    print("Колонки в CSV:", reader.fieldnames)

    for row in reader:
        sku_raw = (
            row.get("SKU (заполняем)")
            or row.get("SKU")
            or row.get("sku")
            or ""
        ).strip()

        if not sku_raw.isdigit():
            continue

        nm_id = int(sku_raw)
        sku_dir = os.path.join(OUT_DIR, str(nm_id))
        os.makedirs(sku_dir, exist_ok=True)

        print(f"\nSKU {nm_id}: ищу basket...")

        basket = find_working_basket(nm_id)

        if basket is None:
            print(f"NO BASKET FOUND: {nm_id}")
            no_basket += 1
            continue

        print(f"FOUND basket-{basket:02d}")

        for image_number in range(1, MAX_IMAGES_PER_SKU + 1):
            filepath = os.path.join(sku_dir, f"{image_number:02d}.webp")

            if os.path.exists(filepath):
                continue

            url = build_wb_image_url(nm_id, image_number, basket)

            ok = download_image(url, filepath)

            if ok:
                print(f"OK {image_number}: {filepath}")
                downloaded += 1
            else:
                missing += 1

print("")
print(f"Downloaded new: {downloaded}")
print(f"Missing/not found: {missing}")
print(f"No basket found: {no_basket}")
print(f"Папка с картинками: {OUT_DIR}")