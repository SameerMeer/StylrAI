
import re

from ai_engine.services.groq_client import GroqService
from ai_engine.services.catalogue_service import search_products
from ai_engine.prompts.stylist_prompt import STYLIST_SYSTEM_PROMPT


COLOURS = {
    "black", "white", "blue", "red", "green",
    "brown", "grey", "gray", "pink", "yellow",
    "beige", "navy", "purple", "orange"
}

GENDER_WORDS = {
    "men", "man", "male",
    "women", "woman", "female",
    "boys", "boy", "girls", "girl",
    "unisex"
}

BUDGET_PATTERN = re.compile(
    r"(?:between\s*(?:₹|rs\.?\s*)?[\d,]+\s*"
    r"(?:and|to|-)\s*(?:₹|rs\.?\s*)?[\d,]+"
    r"|(?:under|below|less than|upto|up to|within|"
    r"maximum|max|above|over|more than|greater than|"
    r"minimum|min)\s*(?:₹|rs\.?\s*)?[\d,]+)",
    re.IGNORECASE
)


class StylistChatService:

    def __init__(self):
        self.groq = GroqService()

    def build_catalogue_query(self, message, history):

        previous_messages = [
            item["content"]
            for item in history
            if (
                isinstance(item, dict)
                and item.get("role") == "user"
                and isinstance(item.get("content"), str)
            )
        ]

        previous_query = " ".join(previous_messages[-4:])

        new_words = set(
            re.findall(r"[a-zA-Z]+", message.lower())
        )

        # Replace previous colour when a new colour is requested.
        if new_words & COLOURS:
            previous_query = re.sub(
                r"\b(?:black|white|blue|red|green|brown|grey|"
                r"gray|pink|yellow|beige|navy|purple|orange)\b",
                "",
                previous_query,
                flags=re.IGNORECASE
            )

        # Replace previous gender when a new gender is requested.
        if new_words & GENDER_WORDS:
            previous_query = re.sub(
                r"\b(?:men|man|male|women|woman|female|"
                r"boys|boy|girls|girl|unisex)\b",
                "",
                previous_query,
                flags=re.IGNORECASE
            )

        # Preserve previous budget unless a new budget is provided.
        previous_budget_matches = BUDGET_PATTERN.findall(
            previous_query
        )

        new_budget_matches = BUDGET_PATTERN.findall(message)

        if previous_budget_matches and not new_budget_matches:
            latest_budget = previous_budget_matches[-1]
            previous_query = BUDGET_PATTERN.sub(
                "",
                previous_query
            )
            message = f"{message} {latest_budget}"

        return f"{previous_query} {message}".strip()

    def build_catalogue_context(self, products):

        if not products:
            return """
CATALOGUE STATUS: No matching products found.

Be honest about the absence of matching products.
Never invent products or prices.
Continue offering general fashion advice.
"""

        prices = [
            float(product["price"])
            for product in products
        ]

        return f"""
CATALOGUE STATUS: Matching products found.

Number of products: {len(products)}
Genders: {", ".join(sorted({p["gender"] for p in products}))}
Colours: {", ".join(sorted({p["color"] for p in products}))}
Product types: {", ".join(sorted({p["article_type"] for p in products}))}
Lowest demo price: ₹{min(prices):.2f}
Highest demo price: ₹{max(prices):.2f}

RESPONSE RULES:
- Confirm matching products were found.
- Give practical fashion advice.
- Never mention individual product names or prices.
- Never generate product tables or lists.
- Never invent product specifications.
- Django displays the actual product cards.
- Keep responses concise and conversational.
- Prices are synthetic demo catalogue prices.
"""

    def clean_response(self, reply):

        # Remove Markdown tables.
        reply = re.sub(
            r"(?m)^\|.*\|\s*\n"
            r"(?:\|[-:\s|]+\|\s*\n)?"
            r"(?:\|.*\|\s*\n?)+",
            "",
            reply
        )

        reply = re.sub(r"\n{3,}", "\n\n", reply)

        return reply.strip()

    def chat(self, message, history=None):

        if history is None:
            history = []

        catalogue_query = self.build_catalogue_query(
            message,
            history
        )

        products = search_products(
            catalogue_query,
            limit=6
        )

        catalogue_context = self.build_catalogue_context(
            products
        )

        system_prompt = (
            STYLIST_SYSTEM_PROMPT
            + """

STRICT RULES:
- Give friendly, practical fashion advice.
- Understand conversation history.
- Use the supplied catalogue summary.
- Never invent product information.
- Never claim catalogue access is unavailable.
- Never generate product IDs or URLs.
- Never list individual product names or prices.
- Never create product tables.
- Django independently displays product cards.
- Explain honestly when no matching products exist.
- Do not invent materials, quality or durability claims.
- Keep responses concise and conversational.

"""
            + catalogue_context
        )

        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        messages.extend(history[-10:])

        messages.append({
            "role": "user",
            "content": message
        })

        reply = self.groq.generate_response(messages)
        reply = self.clean_response(reply)

        return {
            "reply": reply,
            "products": products
        }
