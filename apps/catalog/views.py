from decimal import Decimal, InvalidOperation
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from .models import Product
from django.views.decorators.http import require_http_methods
import json

from django.conf import settings
from django.http import JsonResponse

from ai_engine.services.chat_service import StylistChatService

def product_list(request):
    products = Product.objects.filter(is_available=True)

    # Search
    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(product_name__icontains=query)
            | Q(article_type__icontains=query)
            | Q(category__icontains=query)
            | Q(color__icontains=query)
        )

    # Category filter
    category = request.GET.get("category", "").strip()
    if category:
        products = products.filter(category=category)

    # Gender filter
    gender = request.GET.get("gender", "").strip()
    if gender:
        products = products.filter(gender=gender)

    # Colour filter
    color = request.GET.get("color", "").strip()
    if color:
        products = products.filter(color=color)

    # Price filters
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()

    try:
        if min_price:
            value = Decimal(min_price)
            if value >= 0:
                products = products.filter(price__gte=value)
    except InvalidOperation:
        min_price = ""

    try:
        if max_price:
            value = Decimal(max_price)
            if value >= 0:
                products = products.filter(price__lte=value)
    except InvalidOperation:
        max_price = ""

    # Sorting
    sort = request.GET.get("sort", "newest")

    sort_options = {
        "price_low": "price",
        "price_high": "-price",
        "name": "product_name",
        "newest": "-product_id",
    }

    products = products.order_by(
        sort_options.get(sort, "-product_id")
    )

    # Pagination
    paginator = Paginator(products, 24)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "query": query,
        "selected_category": category,
        "selected_gender": gender,
        "selected_color": color,
        "min_price": min_price,
        "max_price": max_price,
        "selected_sort": sort,
        "categories": Product.objects.values_list(
            "category", flat=True
        ).distinct().order_by("category"),
        "genders": Product.objects.values_list(
            "gender", flat=True
        ).distinct().order_by("gender"),
        "colors": Product.objects.exclude(
            color=""
        ).values_list(
            "color", flat=True
        ).distinct().order_by("color"),
    }

    return render(request, "catalog/product_list.html", context)


def product_detail(request, product_id):
    product = get_object_or_404(
        Product,
        product_id=product_id,
        is_available=True
    )

    related_products = Product.objects.filter(
        category=product.category,
        is_available=True
    ).exclude(
        product_id=product.product_id
    )[:8]

    context = {
        "product": product,
        "related_products": related_products,
    }

    return render(request, "catalog/product_detail.html", context)
def get_cart(request):
    return request.session.setdefault("cart", {})


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product,
        product_id=product_id,
        is_available=True
    )

    cart = get_cart(request)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1

    quantity = max(1, min(quantity, 99))

    current_quantity = int(cart.get(product_id, 0))
    cart[product_id] = min(current_quantity + quantity, 99)

    request.session.modified = True

    return redirect("catalog:cart_detail")


def cart_detail(request):
    cart = get_cart(request)

    products = Product.objects.filter(
        product_id__in=cart.keys(),
        is_available=True
    )

    cart_items = []
    total = Decimal("0.00")

    for product in products:
        quantity = int(cart.get(product.product_id, 0))
        if quantity <= 0:
            continue

        item_total = product.price * quantity
        total += item_total

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "item_total": item_total,
        })

    return render(request, "catalog/cart.html", {
        "cart_items": cart_items,
        "total": total,
    })


@require_POST
def update_cart(request, product_id):
    cart = get_cart(request)

    if product_id in cart:
        try:
            quantity = int(request.POST.get("quantity", 1))
        except (ValueError, TypeError):
            quantity = 1

        if quantity <= 0:
            cart.pop(product_id)
        else:
            cart[product_id] = min(quantity, 99)

        request.session.modified = True

    return redirect("catalog:cart_detail")


@require_POST
def remove_from_cart(request, product_id):
    cart = get_cart(request)
    cart.pop(product_id, None)
    request.session.modified = True

    return redirect("catalog:cart_detail")
@require_http_methods(["GET", "POST"])
def checkout(request):
    cart = get_cart(request)

    products = Product.objects.filter(
        product_id__in=cart.keys(),
        is_available=True
    )

    cart_items = []
    total = Decimal("0.00")

    for product in products:
        quantity = int(cart.get(product.product_id, 0))

        if quantity <= 0:
            continue

        item_total = product.price * quantity
        total += item_total

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "item_total": item_total,
        })

    if not cart_items:
        return redirect("catalog:cart_detail")

    if request.method == "POST":
        address = request.POST.get("address", "").strip()

        if not address:
            return render(request, "catalog/checkout.html", {
                "cart_items": cart_items,
                "total": total,
                "error": "Please enter your delivery address.",
            })

        context = {
            "address": address,
            "cart_items": cart_items,
            "total": total,
        }

        # No order history or customer data stored.
        request.session["cart"] = {}

        return render(
            request,
            "catalog/checkout_success.html",
            context
        )

    return render(request, "catalog/checkout.html", {
        "cart_items": cart_items,
        "total": total,
    })


@require_POST
def stylist_chat_api(request):

    try:
        data = json.loads(request.body)

        message = data.get("message", "")
        history = data.get("history", [])
        state = data.get("conversation_state", {})

        if not isinstance(message, str):
            return JsonResponse({
                "error": "Invalid message."
            }, status=400)

        message = message.strip()

        if not message:
            return JsonResponse({
                "error": "Please enter a message."
            }, status=400)

        if len(message) > 1000:
            return JsonResponse({
                "error": "Message is too long."
            }, status=400)

        # Validate conversation history.
        if not isinstance(history, list):
            history = []

        clean_history = []

        for item in history[-10:]:

            if not isinstance(item, dict):
                continue

            role = item.get("role")
            content = item.get("content")

            if role not in ("user", "assistant"):
                continue

            if not isinstance(content, str):
                continue

            clean_history.append({
                "role": role,
                "content": content[:2000]
            })

        # Validate conversation state.
        if not isinstance(state, dict):
            state = {}

        allowed_fields = {
            "intent",
            "gender",
            "category",
            "colour",
            "occasion",
            "style",
            "comfort",
            "budget",
            "complete_outfit",
            "outer_layer",
        }

        clean_state = {
            key: value
            for key, value in state.items()
            if key in allowed_fields
        }

        # Run the stylist service.
        result = StylistChatService().chat(
            message,
            clean_history,
            clean_state
        )

        # Prepare actual catalogue products.
        products = []

        for product in result["products"]:

            product["product_url"] = request.build_absolute_uri(
                product["product_url"]
            )

            product["image_url"] = request.build_absolute_uri(
                settings.MEDIA_URL + product["image_path"]
            )

            products.append(product)

        return JsonResponse({
            "reply": result["reply"],
            "products": products,
            "conversation_state": result["conversation_state"],
            "needs_clarification": result["needs_clarification"],
        })

    except json.JSONDecodeError:

        return JsonResponse({
            "error": "Invalid request data."
        }, status=400)

    except Exception:

        return JsonResponse({
            "error": "The stylist is temporarily unavailable. Please try again."
        }, status=503)

def stylist_chat_page(request):
    return render(request, "stylist/chat.html")