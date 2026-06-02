import os
import json

GROUPS = [
    {
        "group": "competitor",
        "source_name": "WB_new_konkurent",
        "dir": "assets/WB_new_konkurent",
    },
    {
        "group": "lider",
        "source_name": "WB_Lider",
        "dir": "assets/WB_Lider",
    },
]

OUT_PATH = "data/manifests/wb_photo_funnel_manifest.json"

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)

manifest = []

for group in GROUPS:
    base_dir = group["dir"]

    if not os.path.isdir(base_dir):
        print(f"SKIP: папка не найдена: {base_dir}")
        continue

    for sku in sorted(os.listdir(base_dir)):
        sku_dir = os.path.join(base_dir, sku)

        if not os.path.isdir(sku_dir):
            continue

        images = []

        for filename in sorted(os.listdir(sku_dir)):
            if filename.lower().endswith((".webp", ".jpg", ".jpeg", ".png")):
                images.append(os.path.join(sku_dir, filename).replace("\\", "/"))

        manifest.append({
            "group": group["group"],
            "source_name": group["source_name"],
            "sku": sku,
            "images_count": len(images),
            "images": images,
        })

with open(OUT_PATH, "w", encoding="utf-8") as file:
    json.dump(manifest, file, ensure_ascii=False, indent=2)

print(f"OK: создан {OUT_PATH}")
print(f"Всего карточек: {len(manifest)}")
print(f"Всего изображений: {sum(item['images_count'] for item in manifest)}")

print("")
print("Карточки:")
for item in sorted(manifest, key=lambda x: (x["group"], -x["images_count"])):
    print(f"{item['group']:10} | {item['sku']} | {item['images_count']} фото")