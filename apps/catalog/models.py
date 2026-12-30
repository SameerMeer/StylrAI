from django.db import models


class Product(models.Model):

    product_id = models.CharField(
        max_length=20,
        primary_key=True
    )

    product_name = models.CharField(max_length=255)

    gender = models.CharField(max_length=30, db_index=True)

    category = models.CharField(max_length=100, db_index=True)

    subcategory = models.CharField(max_length=100, db_index=True)

    article_type = models.CharField(max_length=100, db_index=True)

    color = models.CharField(max_length=50, blank=True, default="")

    season = models.CharField(max_length=30, blank=True, default="")

    year = models.IntegerField(null=True, blank=True)

    usage = models.CharField(max_length=50, blank=True, default="")

    image_path = models.CharField(max_length=255)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    sizes = models.JSONField(default=list)

    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["product_name"]
        indexes = [
            models.Index(fields=["category", "subcategory"]),
            models.Index(fields=["gender", "category"]),
            models.Index(fields=["price"]),
        ]

    def __str__(self):
        return f"{self.product_name} - ₹{self.price}"
