@'
import csv
from pathlib import Path
from collections import Counter

file = Path("dataset/processed/products.csv")

with file.open(encoding="utf-8-sig", newline="") as f:
    products = list(csv.DictReader(f))

prices = [float(p["price"]) for p in products]
sizes = Counter(p["sizes"] for p in products)
availability = Counter(p["availability"] for p in products)

print("\n========== PRODUCT DATA VERIFICATION ==========")
print("Total products:", len(products))
print("Price column:", "price" in products[0])
print("Minimum price: ₹", min(prices))
print("Maximum price: ₹", max(prices))
print("Products with prices:", sum(bool(p["price"]) for p in products))
print("Products with all sizes:", sizes["XS,S,M,L,XL"])
print("Availability:", dict(availability))

print("\nSample products:")
for p in products[:5]:
    print(
        p["product_name"],
        "| ₹", p["price"],
        "|", p["sizes"],
        "|", p["availability"]
    )

valid = (
    len(products) == 44441
    and all(299 <= price <= 2999 for price in prices)
    and sizes["XS,S,M,L,XL"] == 44441
    and availability["Available"] == 44441
)

print("\nFINAL STATUS:", "PASSED" if valid else "CHECK REQUIRED")
'@ | python -# StylrAI Dataset Documentation

## Dataset Source
Myntra Fashion Product Images Small

Source: https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-small

License: MIT (as indicated by the Kaggle dataset listing).

## Processing Summary

- Original metadata records: 44446
- Successfully processed products: 44441
- Rejected records: 5
- Available product images: 44441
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
