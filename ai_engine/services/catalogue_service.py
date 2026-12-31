
import re

from django.db.models import Q
from django.urls import reverse

from apps.catalog.models import Product


STOP_WORDS = {
    "a", "an", "the", "for", "me", "my", "i",
    "show", "find", "suggest", "recommend",
    "something", "please", "under", "below",
    "with", "and", "or", "some", "any",
    "looking", "want", "need", "give",
    "only", "ones", "one", "within",
    "above", "over", "between", "less",
    "than", "more", "maximum", "minimum",
    "upto", "up", "to", "actually", "instead",
    "those", "keep", "budget"
}


GENDER_MAP = {
    "men": "Men",
    "man": "Men",
    "male": "Men",
    "women": "Women",
    "woman": "Women",
    "female": "Women",
    "boys": "Boys",
    "boy": "Boys",
    "girls": "Girls",
    "girl": "Girls",
    "unisex": "Unisex",
}


COLOURS = {
    "black", "white", "blue", "red", "green",
    "brown", "grey", "gray", "pink", "yellow",
    "beige", "navy", "purple", "orange"
}


SHOE_TYPE_MAP = {
    "casual": "Casual Shoes",
    "formal": "Formal Shoes",
    "sports": "Sports Shoes",
}


def extract_budget(query):

    text = query.lower().replace(",", "")

    # Between two prices.
    match = re.search(
        r"between\s*(?:₹|rs\.?\s*)?(\d+)\s*"
        r"(?:and|to|-)\s*(?:₹|rs\.?\s*)?(\d+)",
        text
    )

    if match:
        return {
            "min": float(match.group(1)),
            "max": float(match.group(2))
        }

    # Maximum budget.
    match = re.search(
        r"(?:under|below|less than|upto|up to|within|"
        r"maximum|max)\s*(?:₹|rs\.?\s*)?(\d+)",
        text
    )

    if match:
        return {
            "min": None,
            "max": float(match.group(1))
        }

    # Minimum budget.
    match = re.search(
        r"(?:above|over|more than|greater than|minimum|min)"
        r"\s*(?:₹|rs\.?\s*)?(\d+)",
        text
    )

    if match:
        return {
            "min": float(match.group(1)),
            "max": None
        }

    return None


def search_products(query, limit=6):

    budget = extract_budget(query)

    # Remove budget expressions before keyword matching.
    cleaned_query = re.sub(
        r"(?:under|below|less than|upto|up to|within|"
        r"maximum|max|above|over|more than|greater than|"
        r"minimum|min)\s*(?:₹|rs\.?\s*)?[\d,]+",
        "",
        query.lower()
    )

    cleaned_query = re.sub(
        r"between\s*(?:₹|rs\.?\s*)?[\d,]+\s*"
        r"(?:and|to|-)\s*(?:₹|rs\.?\s*)?[\d,]+",
        "",
        cleaned_query
    )

    # Normalize T-shirt variations.
    cleaned_query = re.sub(
        r"\bt[\s-]?shirts?\b",
        "tshirts",
        cleaned_query
    )

    words = [
        word
        for word in re.findall(r"[a-zA-Z]+", cleaned_query)
        if word not in STOP_WORDS and len(word) > 1
    ]

    if not words:
        return []

    # Detect gender.
    requested_gender = next(
        (
            GENDER_MAP[word]
            for word in words
            if word in GENDER_MAP
        ),
        None
    )

    # Detect requested colours.
    requested_colours = [
        word
        for word in words
        if word in COLOURS
    ]

    # Detect shoe type.
    requested_shoe_type = next(
        (
            SHOE_TYPE_MAP[word]
            for word in words
            if word in SHOE_TYPE_MAP
        ),
        None
    )

    # Remove gender and colour from general keywords.
    search_words = [
        word
        for word in words
        if word not in GENDER_MAP
        and word not in COLOURS
    ]

    queryset = Product.objects.filter(
        is_available=True
    )

    # Mandatory gender filter.
    if requested_gender:
        queryset = queryset.filter(
            gender__iexact=requested_gender
        )

    # Mandatory colour filter.
    for colour in requested_colours:
        queryset = queryset.filter(
            color__icontains=colour
        )

    # Distinguish shirts from T-shirts.
    if "shirts" in words or "shirt" in words:
        queryset = queryset.filter(
            article_type__iexact="Shirts"
        )

    elif "tshirts" in words:
        queryset = queryset.filter(
            article_type__iexact="Tshirts"
        )

    # Distinguish casual, formal and sports shoes.
    if "shoes" in words and requested_shoe_type:
        queryset = queryset.filter(
            article_type__iexact=requested_shoe_type
        )

    # Budget filter.
    if budget:

        if budget["min"] is not None:
            queryset = queryset.filter(
                price__gte=budget["min"]
            )

        if budget["max"] is not None:
            queryset = queryset.filter(
                price__lte=budget["max"]
            )

    # Match product-related keywords.
    if search_words:

        conditions = Q()

        for word in search_words:
            conditions |= (
                Q(product_name__icontains=word)
                | Q(category__icontains=word)
                | Q(subcategory__icontains=word)
                | Q(article_type__icontains=word)
            )

        candidates = queryset.filter(
            conditions
        ).distinct()

    else:
        candidates = queryset

    # Calculate product relevance.
    scored_products = []

    for product in candidates:

        score = 0

        name = product.product_name.lower()
        category = product.category.lower()
        subcategory = product.subcategory.lower()
        article_type = product.article_type.lower()

        for word in search_words:

            if word in article_type:
                score += 8

            if word in subcategory:
                score += 6

            if word in category:
                score += 4

            if word in name:
                score += 2

        if requested_colours:
            score += 10

        scored_products.append(
            (score, product)
        )

    # Higher relevance first, lower price second.
    scored_products.sort(
        key=lambda item: (
            -item[0],
            item[1].price
        )
    )

    # Prepare product response.
    results = []

    for score, product in scored_products[:limit]:

        results.append({
            "product_id": product.product_id,
            "name": product.product_name,
            "price": str(product.price),
            "category": product.category,
            "subcategory": product.subcategory,
            "article_type": product.article_type,
            "color": product.color,
            "gender": product.gender,
            "image_path": product.image_path,
            "product_url": reverse(
                "catalog:product_detail",
                args=[product.product_id]
            ),
        })

    return results
