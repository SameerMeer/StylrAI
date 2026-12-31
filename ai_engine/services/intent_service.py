
import re


COLOURS = {
    "black", "white", "blue", "red", "green",
    "brown", "grey", "gray", "pink", "yellow",
    "beige", "navy", "purple", "orange"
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


CATEGORY_MAP = {
    "tshirt": "Tshirts",
    "tshirts": "Tshirts",
    "shirt": "Shirts",
    "shirts": "Shirts",
    "jeans": "Jeans",
    "trousers": "Trousers",
    "pants": "Trousers",
    "shoes": "Shoes",
    "sneakers": "Shoes",
    "saree": "Sarees",
    "sarees": "Sarees",
    "dress": "Dresses",
    "dresses": "Dresses",
    "kurta": "Kurtas",
    "kurtas": "Kurtas",
    "jacket": "Jackets",
    "jackets": "Jackets",
    "shorts": "Shorts",
    "skirts": "Skirts",
    "hoodie": "Hoodies",
    "hoodies": "Hoodies",
}


OCCASIONS = {
    "weekend outing": (
        "weekend outing",
        "weekend",
        "outing",
    ),
    "college": ("college", "university"),
    "office": ("office", "workwear"),
    "party": ("party", "birthday party"),
    "wedding": ("wedding", "marriage"),
    "date": ("date", "date night"),
    "travel": ("travel", "travelling", "trip"),
    "gym": ("gym", "workout"),
}


STYLE_WORDS = {
    "smart casual": "Smart Casual",
    "streetwear": "Streetwear",
    "traditional": "Traditional",
    "casual": "Casual",
    "formal": "Formal",
    "minimal": "Minimal",
    "sporty": "Sporty",
}


# ------------------------------------------------------
# 1. EXTRACT BUDGET
# ------------------------------------------------------

def extract_budget(message):

    text = message.lower().replace(",", "")

    match = re.search(
        r"between\s*(?:₹|rs\.?\s*)?(\d+)\s*"
        r"(?:and|to|-)\s*(?:₹|rs\.?\s*)?(\d+)",
        text
    )

    if match:
        return {
            "min": int(match.group(1)),
            "max": int(match.group(2))
        }

    match = re.search(
        r"(?:under|below|less than|upto|up to|within|maximum|max)\s*(?:₹|rs\.?\s*)?(\d+)",
        text
    )

    if match:
        return {
            "min": None,
            "max": int(match.group(1))
        }

    match = re.search(
        r"(?:above|over|more than|greater than|minimum|min)\s*(?:₹|rs\.?\s*)?(\d+)",
        text
    )

    if match:
        return {
            "min": int(match.group(1)),
            "max": None
        }

    return None


# ------------------------------------------------------
# 2. EXTRACT CUSTOMER PREFERENCES
# ------------------------------------------------------

def extract_preferences(message, current_state=None):

    state = dict(current_state or {})
    text = message.lower()

    # --------------------------------------------------
    # DETECT INTENT SWITCHES
    # --------------------------------------------------

    explicit_styling_switch_phrases = (
        "forget shopping",
        "stop shopping",
        "no shopping",
        "instead suggest an outfit",
        "suggest a complete outfit",
        "give me outfit ideas",
        "outfit ideas instead",
        "just give me styling advice",
    )

    product_switch_phrases = (
        "start shopping",
        "back to shopping",
        "show me",
        "find products",
        "find me",
        "looking for",
        "i want to buy",
        "looking to buy",
        "recommend products",
        "suggest products",
    )

    styling_request_phrases = (
        "complete outfit",
        "full outfit",
        "suggest an outfit",
        "outfit ideas",
        "college outfit",
        "office outfit",
        "weekend outfit",
        "wedding outfit",
        "party outfit",
        "casual outfit",
    )

    # Explicit styling switch has highest priority.
    if any(
        phrase in text
        for phrase in explicit_styling_switch_phrases
    ):

        state["intent"] = "styling_advice"

        # Clear old shopping filters.
        state.pop("category", None)
        state.pop("budget", None)
        state.pop("colour", None)
        state.pop("style", None)

    # Explicit product discovery request.
    elif any(
        phrase in text
        for phrase in product_switch_phrases
    ):

        state["intent"] = "product_discovery"

        # Clear styling-specific state.
        state.pop("complete_outfit", None)
        state.pop("outer_layer", None)

    # Recognise outfit requests without requiring
    # the customer to explicitly say "forget shopping".
    elif any(
        phrase in text
        for phrase in styling_request_phrases
    ):

        state["intent"] = "styling_advice"

        state.pop("category", None)
        state.pop("budget", None)
        state.pop("colour", None)
        state.pop("style", None)

    # Detect initial intent.
    elif not state.get("intent"):

        advice_words = (
            "what goes well",
            "how to style",
            "match with",
            "colour combination",
            "fashion advice",
            "outfit",
        )

        product_words = (
            "want",
            "looking for",
            "show me",
            "find",
            "buy",
            "shop",
            "recommend",
            "need",
            "something to wear",
        )

        if any(
            word in text
            for word in advice_words
        ):

            state["intent"] = "styling_advice"

        elif any(
            word in text
            for word in product_words
        ):

            state["intent"] = "product_discovery"

        else:

            state["intent"] = "general_fashion"

    # --------------------------------------------------
    # DETECT COMPLETE OUTFIT REQUEST
    # --------------------------------------------------

    complete_outfit_phrases = (
        "complete outfit",
        "full outfit",
        "suggest an outfit",
        "suggest a complete outfit",
        "give me outfit ideas",
        "outfit ideas",
        "college outfit",
        "office outfit",
        "weekend outfit",
        "wedding outfit",
        "party outfit",
        "casual outfit",
    )

    if (
        state.get("intent") == "styling_advice"
        and any(
            phrase in text
            for phrase in complete_outfit_phrases
        )
    ):

        state["complete_outfit"] = True

    # --------------------------------------------------
    # EXTRACT GENDER
    # --------------------------------------------------

    words = set(
        re.findall(r"[a-zA-Z]+", text)
    )

    for word, gender in GENDER_MAP.items():

        if word in words:
            state["gender"] = gender
            break

    # --------------------------------------------------
    # EXTRACT COLOUR
    # --------------------------------------------------

    for colour in COLOURS:

        if re.search(
            rf"\b{re.escape(colour)}\b",
            text
        ):

            state["colour"] = colour
            break

    # --------------------------------------------------
    # EXTRACT PRODUCT CATEGORY
    # --------------------------------------------------

    # Categories are shopping filters.
    # Do not store them during styling conversations.

    if state.get("intent") == "product_discovery":

        for keyword, category in CATEGORY_MAP.items():

            if re.search(
                rf"\b{re.escape(keyword)}\b",
                text
            ):

                state["category"] = category
                break

    # --------------------------------------------------
    # EXTRACT OCCASION
    # --------------------------------------------------

    for occasion, keywords in OCCASIONS.items():

        if any(
            re.search(
                rf"\b{re.escape(keyword)}\b",
                text
            )
            for keyword in keywords
        ):

            state["occasion"] = occasion
            break

    # --------------------------------------------------
    # EXTRACT STYLE
    # --------------------------------------------------

    for keyword, style in STYLE_WORDS.items():

        if re.search(
            rf"\b{re.escape(keyword)}\b",
            text
        ):

            state["style"] = style
            break

    # --------------------------------------------------
    # EXTRACT OUTER LAYER PREFERENCE
    # --------------------------------------------------

    exclude_jacket_phrases = (
        "avoid jacket",
        "avoid jackets",
        "no jacket",
        "no jackets",
        "without jacket",
        "without jackets",
        "remove jacket",
        "remove the jacket",
        "don't include a jacket",
        "do not include a jacket",
        "don't include jacket",
        "do not include jacket",
    )

    if any(
        phrase in text
        for phrase in exclude_jacket_phrases
    ):

        state["outer_layer"] = "none"

    elif re.search(
        r"\b(include|add|with|wear)\b.{0,35}\b(jacket|jackets)\b",
        text
    ) or re.search(
        r"\b(jacket|jackets)\b.{0,35}\b(include|add)\b",
        text
    ):

        if "lightweight" in text:
            state["outer_layer"] = "lightweight jacket"

        else:
            state["outer_layer"] = "jacket"

    # --------------------------------------------------
    # EXTRACT COMFORT PREFERENCE
    # --------------------------------------------------

    negative_comfort = (
        r"\bnot comfortable\b",
        r"\buncomfortable\b",
        r"\bcomfort is not important\b",
        r"\bcomfort isn't important\b",
        r"\bcomfort doesn't matter\b",
        r"\bcomfort is not a priority\b",
        r"\bno need for comfort\b",
        r"\bdon't need comfort\b",
        r"\bdo not need comfort\b",
        r"\bcomfort is unnecessary\b",
    )

    if any(
        re.search(pattern, text)
        for pattern in negative_comfort
    ):

        state["comfort"] = False

    elif re.search(
        r"\b(comfortable|comfort|comfy)\b",
        text
    ):

        state["comfort"] = True

    # --------------------------------------------------
    # EXTRACT BUDGET
    # --------------------------------------------------

    budget = extract_budget(message)

    if (
        budget is not None
        and state.get("intent") == "product_discovery"
    ):

        state["budget"] = budget

    return state


# ------------------------------------------------------
# 3. CHECK MISSING INFORMATION
# ------------------------------------------------------

def get_missing_information(state):

    if state.get("intent") != "product_discovery":
        return []

    missing = []

    if not state.get("gender"):
        missing.append("gender")

    if not state.get("category"):
        missing.append("category")

    return missing


# ------------------------------------------------------
# 4. GENERATE FOLLOW-UP QUESTION
# ------------------------------------------------------

def get_follow_up_question(missing):

    if not missing:
        return None

    if "gender" in missing:

        return (
            "Are you looking for men's, women's, "
            "or unisex clothing?"
        )

    if "category" in missing:

        return (
            "What type of clothing or footwear "
            "are you looking for?"
        )

    return None


# ------------------------------------------------------
# 5. CHECK WHETHER CATALOGUE SEARCH IS REQUIRED
# ------------------------------------------------------

def should_search_catalogue(state):

    if state.get("intent") != "product_discovery":
        return False

    return len(
        get_missing_information(state)
    ) == 0
