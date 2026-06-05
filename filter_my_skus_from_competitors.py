import csv
import os
import shutil

CSV_PATH = "data/competitors.csv"
MY_SKUS_PATH = "data/my_skus.txt"
OUT_CSV_PATH = "data/competitors_clean.csv"
REMOVED_CSV_PATH = "data/removed_my_skus.csv"
IMAGES_DIR = "assets/competitors"
REMOVED_IMAGES_DIR = "assets/removed_my_skus"

SKU_COLUMN = "SKU (заполняем)"


def load_my_skus(path):
    with open(path, "r", encoding="utf-8") as f:
        return {
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        }


my_skus = load_my_skus(MY_SKUS_PATH)

kept_rows = []
removed_rows = []

with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames

    if SKU_COLUMN not in fieldnames:
        raise ValueError(f"Не найдена колонка SKU: {SKU_COLUMN}. Найдены колонки: {fieldnames}")

    for row in reader:
        sku = (row.get(SKU_COLUMN) or "").strip()

        if sku in my_skus:
            removed_rows.append(row)
        else:
            kept_rows.append(row)


with open(OUT_CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(kept_rows)


with open(REMOVED_CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(removed_rows)


os.makedirs(REMOVED_IMAGES_DIR, exist_ok=True)

for row in removed_rows:
    sku = (row.get(SKU_COLUMN) or "").strip()

    src_dir = os.path.join(IMAGES_DIR, sku)
    dst_dir = os.path.join(REMOVED_IMAGES_DIR, sku)

    if os.path.isdir(src_dir):
        if os.path.exists(dst_dir):
            shutil.rmtree(dst_dir)

        shutil.move(src_dir, dst_dir)
        print(f"MOVED IMAGES: {src_dir} -> {dst_dir}")


print("")
print(f"Всего своих SKU в списке исключения: {len(my_skus)}")
print(f"Удалено из конкурентов: {len(removed_rows)}")
print(f"Осталось конкурентов: {len(kept_rows)}")
print(f"Чистый CSV: {OUT_CSV_PATH}")
print(f"Удалённые строки: {REMOVED_CSV_PATH}")
print(f"Картинки своих SKU перенесены в: {REMOVED_IMAGES_DIR}")