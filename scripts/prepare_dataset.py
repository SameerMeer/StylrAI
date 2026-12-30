import csv
import json
import random
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "dataset" / "incoming"
IMAGE_DIR = SOURCE / "images"
OUTPUT = ROOT / "dataset" / "processed"
DOCS = ROOT / "documentation"

CSV_FILE = SOURCE / "styles.csv"

OUTPUT.mkdir(parents=True, exist_ok=True)
DOCS.mkdir(parents=True, exist_ok=True)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

print("Reading dataset...")

with CSV_FILE.open("r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    rows = list(reader)

images = {
    path.stem: path
    for path in IMAGE_DIR.iterdir()
    if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
}

seen_ids = set()
rng = random.Random(42)
products = []
rejected = []

for row in rows:
    product_id = (row.get("id") or "").strip()
    product_name = (row.get("productDisplayName") or "").strip()

    if not product_id:
        rejected.append({**row, "rejection_reason": "Missing product ID"})
        continue

    if product_id in seen_ids:
        rejected.append({**row, "rejection_reason": "Duplicate product ID"})
        continue

    seen_ids.add(product_id)

    image = images.get(product_id)

    if image is None:
        rejected.append({**row, "rejection_reason": "Product image not found"})
        continue

    if not product_name:
        rejected.append({**row, "rejection_reason": "Missing product name"})
        continue

    products.append(
        {
            "product_id": product_id,
            "gender": (row.get("gender") or "").strip(),
            "category": (row.get("masterCategory") or "").strip(),
            "subcategory": (row.get("subCategory") or "").strip(),
            "article_type": (row.get("articleType") or "").strip(),
            "color": (row.get("baseColour") or "").strip(),
            "season": (row.get("season") or "").strip(),
            "year": (row.get("year") or "").strip(),
            "usage": (row.get("usage") or "").strip(),
            "product_name": product_name,
            "image_path": image.relative_to(ROOT).as_posix(),
            "price": f"{rng.randint(299, 2999)}.00",
            "sizes": "XS,S,M,L,XL",
            "availability": "Available",
        }
    )

product_fields = [
    "product_id",
    "gender",
    "category",
    "subcategory",
    "article_type",
    "color",
    "season",
    "year",
    "usage",
    "product_name",
    "image_path",
    "price",
    "sizes",
    "availability",
]

products_file = OUTPUT / "products.csv"

with products_file.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=product_fields)
    writer.writeheader()
    writer.writerows(products)

rejected_file = OUTPUT / "rejected_records.csv"

rejected_fields = list(rows[0].keys()) + ["rejection_reason"]

with rejected_file.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=rejected_fields)
    writer.writeheader()
    writer.writerows(rejected)

category_counts = Counter(p["category"] for p in products)
gender_counts = Counter(p["gender"] for p in products)
article_counts = Counter(p["article_type"] for p in products)

report = {
    "source": "Myntra Fashion Product Images Small",
    "source_records": len(rows),
    "processed_products": len(products),
    "rejected_records": len(rejected),
    "available_images": len(images),
    "categories": dict(category_counts),
    "genders": dict(gender_counts),
    "top_15_article_types": dict(article_counts.most_common(15)),
    "missing_optional_values": {
        field: sum(not p[field] for p in products)
        for field in ["season", "year", "usage", "color"]
    },
}

report_file = OUTPUT / "dataset_report.json"
report_file.write_text(json.dumps(report, indent=4), encoding="utf-8")

documentation = f"""# StylrAI Dataset Documentation

## Dataset Source
Myntra Fashion Product Images Small

Source: https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-small

License: MIT (as indicated by the Kaggle dataset listing).

## Processing Summary

- Original metadata records: {len(rows)}
- Successfully processed products: {len(products)}
- Rejected records: {len(rejected)}
- Available product images: {len(images)}
- Duplicate product IDs: 0 in the audited source dataset.

## Processing Rules

1. Match each metadata ID with an image filename.
2. Exclude records without a matching image.
3. Exclude duplicate IDs and records without product names.
4. Preserve missing optional metadata as empty values.
5. Keep original image files unchanged.

## Processed Fields

- product_id
- gender
- category
- subcategory
- article_type
- color
- season
- year
- usage
- product_name
- image_path

## Limitations

Prices are randomly generated demo prices between INR 299 and INR 2999.
All products are assigned XS, S, M, L and XL sizes.
Products are treated as unlimited and always available.
These values are demo settings, not real market prices.

## Generated Files

- dataset/processed/products.csv
- dataset/processed/rejected_records.csv
- dataset/processed/dataset_report.json
"""

(DOCS / "DATASET_DOCUMENTATION.md").write_text(documentation, encoding="utf-8")

print("\n========== PROCESSING COMPLETE ==========")
print("Original records:", len(rows))
print("Processed products:", len(products))
print("Rejected records:", len(rejected))
print("\nGenerated files:")
print(products_file)
print(rejected_file)
print(report_file)
print(DOCS / "DATASET_DOCUMENTATION.md")
print("\nTop categories:")

for category, count in category_counts.most_common():
    print(f"{category}: {count}")

print("\n=========================================")
