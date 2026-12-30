import csv
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import Product


class Command(BaseCommand):
    help = "Import or update StylrAI products from the processed CSV."

    def add_arguments(self, parser):
        parser.add_argument(
            "--batch-size",
            type=int,
            default=1000,
            help="Number of products processed per batch."
        )

    def handle(self, *args, **options):
        root = Path.cwd()
        csv_file = root / "dataset" / "processed" / "products.csv"
        batch_size = options["batch_size"]

        if not csv_file.is_file():
            raise CommandError(f"Dataset file not found: {csv_file}")

        if batch_size < 1:
            raise CommandError("Batch size must be greater than zero.")

        self.stdout.write("Reading product dataset...")

        products = []
        processed = 0

        try:
            with csv_file.open(
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:
                reader = csv.DictReader(file)

                required = {
                    "product_id", "product_name", "gender",
                    "category", "subcategory", "article_type",
                    "color", "season", "year", "usage",
                    "image_path", "price", "sizes", "availability"
                }

                missing = required - set(reader.fieldnames or [])

                if missing:
                    raise CommandError(
                        f"CSV is missing columns: {sorted(missing)}"
                    )

                for row in reader:
                    year_value = (row["year"] or "").strip()

                    sizes = [
                        size.strip()
                        for size in (row["sizes"] or "").split(",")
                        if size.strip()
                    ]

                    product = Product(
                        product_id=row["product_id"].strip(),
                        product_name=row["product_name"].strip(),
                        gender=row["gender"].strip(),
                        category=row["category"].strip(),
                        subcategory=row["subcategory"].strip(),
                        article_type=row["article_type"].strip(),
                        color=(row["color"] or "").strip(),
                        season=(row["season"] or "").strip(),
                        year=int(year_value) if year_value else None,
                        usage=(row["usage"] or "").strip(),
                        image_path=row["image_path"].strip(),
                        price=Decimal(row["price"]),
                        sizes=sizes,
                        is_available=(
                            row["availability"].strip().lower()
                            == "available"
                        ),
                    )

                    products.append(product)

                    if len(products) >= batch_size:
                        self.save_batch(products)
                        processed += len(products)
                        products.clear()

                        self.stdout.write(
                            f"Processed {processed} products..."
                        )

                if products:
                    self.save_batch(products)
                    processed += len(products)

        except (ValueError, ArithmeticError) as exc:
            raise CommandError(
                f"Invalid product data encountered: {exc}"
            ) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Import completed successfully. "
                f"{processed} products processed."
            )
        )

        self.stdout.write(
            f"Total products currently in database: {Product.objects.count()}"
        )

    @transaction.atomic
    def save_batch(self, products):
        Product.objects.bulk_create(
            products,
            batch_size=1000,
            update_conflicts=True,
            update_fields=[
                "product_name",
                "gender",
                "category",
                "subcategory",
                "article_type",
                "color",
                "season",
                "year",
                "usage",
                "image_path",
                "price",
                "sizes",
                "is_available",
            ],
            unique_fields=["product_id"],
        )
