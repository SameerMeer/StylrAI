from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "product_id",
        "product_name",
        "category",
        "gender",
        "price",
        "is_available",
    )

    list_filter = (
        "category",
        "gender",
        "is_available",
    )

    search_fields = (
        "product_id",
        "product_name",
        "article_type",
    )

    list_per_page = 50
