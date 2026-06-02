import os
import json
import requests

CONFIGS = [
    {
        "name": "wb_competitors",
        "input_path": "data/input/wb_competitors.txt",
        "output_dir": "assets/WB_new_konkurent",
        "manifest_path": "data/manifests/wb_competitors_manifest.json",
    },
    {
        "name": "wb_lider",
        "input_path": "data/input/wb_lider.txt",
        "output_dir": "assets/WB_Lider",
        "manifest_path": "data/manifests/wb_lider_manifest.json",
    },
]

MAX_IMAGES_PER_SKU = 25
MAX_BASKET = 80


def read_skus(path):
    if not os.path.exists(path):
        return []

    skus = []

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            value = line.strip()

            if not value:
                continue

            # Если вставили ссылку WB, вытаскиваем SKU из URL.
            # Пример: https://www.wildberries.ru/catalog/317368770/detail.aspx
            if "wildberries.ru/catalog/" in value:
                parts = value.split("/catalog/")
                if len(parts) > 1:
                    value = parts[1].split("/")[0].strip()

            if value.isdigit():
                skus.append(value)

    # убираем дубли, сохраняем порядок
    seen = set()
    result = []

    for sku in skus:
        if sku not in seen:
            result.append(sku)
            seen.add(sku)

    return result


def build_wb_image_url(nm_id, image_number, basket):
    vol = nm_id // 100000
    part = nm_id // 1000

    return (
        f"https://basket-{basket:02d}.wbbasket.ru/"
        f"vol{vol}/part{part}/{nm_id}/images/big/{image_number}.webp"
    )


def download_bytes(url):
    try:
        response = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        if response.status_code != 200:
            return None

        if len(response.content) < 1000:
            return None

        return response.content

    except Exception:
        return None


def find_working_basket(nm_id):
    for basket in range(1, MAX_BASKET + 1):
        url = build_wb_image_url(nm_id, 1, basket)
        content = download_bytes(url)

        if content:
            return basket

    return None


def process_config(config):
    input_path = config["input_path"]
    output_dir = config["output_dir"]
    manifest_path = config["manifest_path"]

    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)

    skus = read_skus(input_path)

    print("")
    print("=" * 60)
    print(f"Блок: {config['name']}")
    print(f"Файл артикулов: {input_path}")
    print(f"Найдено SKU: {len(skus)}")
    print("=" * 60)

    manifest = []
    downloaded_new = 0

    for sku in skus:
        nm_id = int(sku)
        sku_dir = os.path.join(output_dir, sku)
        os.makedirs(sku_dir, exist_ok=True)

        print(f"\nSKU {sku}: ищу basket...")

        basket = find_working_basket(nm_id)

        if basket is None:
            print(f"NO BASKET FOUND: {sku}")
            manifest.append({
                "sku": sku,
                "basket": None,
                "images_count": 0,
                "images": [],
                "status": "no_basket_found"
            })
            continue

        print(f"FOUND basket-{basket:02d}")

        images = []

        for image_number in range(1, MAX_IMAGES_PER_SKU + 1):
            filename = f"{image_number:02d}.webp"
            filepath = os.path.join(sku_dir, filename)

            if os.path.exists(filepath):
                images.append(filepath.replace("\\", "/"))
                continue

            url = build_wb_image_url(nm_id, image_number, basket)
            content = download_bytes(url)

            if content:
                with open(filepath, "wb") as file:
                    file.write(content)

                images.append(filepath.replace("\\", "/"))
                downloaded_new += 1
                print(f"OK {image_number}: {filepath}")

        manifest.append({
            "sku": sku,
            "basket": basket,
            "images_count": len(images),
            "images": images,
            "status": "ok" if images else "no_images"
        })

    with open(manifest_path, "w", encoding="utf-8") as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2)

    print("")
    print(f"OK: manifest создан: {manifest_path}")
    print(f"Новых изображений скачано: {downloaded_new}")
    print(f"Всего изображений в блоке: {sum(item['images_count'] for item in manifest)}")


def main():
    for config in CONFIGS:
        process_config(config)


if __name__ == "__main__":
    main()