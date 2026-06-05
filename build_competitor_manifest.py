import csv
import os
import json

CSV_PATH = "data/competitors.csv"
IMAGES_DIR = "assets/competitors"
OUT_PATH = "data/competitors_manifest.json"

manifest = []

with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as csv_file:
    reader = csv.DictReader(csv_file)

    for row in reader:
        sku = (row.get("SKU (заполняем)") or "").strip()
        url = (row.get("URL") or "").strip()

        if not sku:
            continue

        sku_dir = os.path.join(IMAGES_DIR, sku)
        images = []

        if os.path.isdir(sku_dir):
            for filename in sorted(os.listdir(sku_dir)):
                if filename.lower().endswith((".webp", ".jpg", ".jpeg", ".png")):
                    images.append(os.path.join(sku_dir, filename).replace("\\", "/"))

        manifest.append({
            "sku": sku,
            "url": url,
            "images_count": len(images),
            "images": images
        })

with open(OUT_PATH, "w", encoding="utf-8") as file:
    json.dump(manifest, file, ensure_ascii=False, indent=2)

total_images = sum(item["images_count"] for item in manifest)

print(f"OK: создан файл {OUT_PATH}")
print(f"Товаров в manifest: {len(manifest)}")
print(f"Всего изображений: {total_images}")

print("")
print("Проверка по SKU:")
for item in manifest:
    print(f"{item['sku']}: {item['images_count']} фото")