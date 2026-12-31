
import re

from ai_engine.services.groq_client import GroqService
from ai_engine.services.catalogue_service import search_products
from ai_engine.prompts.stylist_prompt import STYLIST_SYSTEM_PROMPT

from ai_engine.services.intent_service import (
    extract_preferences,
    get_missing_information,
    get_follow_up_question,
    should_search_catalogue,
)


class StylistChatService:

    def __init__(self):
        self.groq = GroqService()

    # --------------------------------------------------
    # BUILD CATALOGUE SEARCH QUERY
    # --------------------------------------------------

    def build_catalogue_query(self, state):

        query_parts = []

        category = state.get("category")

        if category == "Shoes":

            shoe_style_map = {
                "Casual": "casual",
                "Formal": "formal",
                "Sporty": "sports",
            }

            shoe_type = shoe_style_map.get(
                state.get("style")
            )

            if shoe_type:
                query_parts.append(shoe_type)

            query_parts.append("shoes")

        elif category:
            query_parts.append(category)

        if state.get("gender"):
            query_parts.append(state["gender"])

        if state.get("colour"):
            query_parts.append(state["colour"])

        budget = state.get("budget")

        if isinstance(budget, dict):

            minimum = budget.get("min")
            maximum = budget.get("max")

            if minimum is not None and maximum is not None:
                query_parts.append(
                    f"between {minimum} and {maximum}"
                )

            elif maximum is not None:
                query_parts.append(
                    f"under {maximum}"
                )

            elif minimum is not None:
                query_parts.append(
                    f"above {minimum}"
                )

        return " ".join(query_parts)

    # --------------------------------------------------
    # BUILD CATALOGUE CONTEXT
    # --------------------------------------------------

    def build_catalogue_context(self, products):

        if not products:

            return """
CATALOGUE STATUS: No matching products found.

Be honest about the absence of matching products.

Never invent:
- Product names
- Product prices
- Product specifications
- Product availability

Do not suggest that unavailable products exist.

Offer general styling alternatives where useful.
"""

        genders = sorted({
            product["gender"]
            for product in products
        })

        colours = sorted({
            product["color"]
            for product in products
        })

        product_types = sorted({
            product["article_type"]
            for product in products
        })

        return f"""
CATALOGUE STATUS: Matching products found.

Number of products: {len(products)}

Genders:
{", ".join(genders)}

Colours:
{", ".join(colours)}

Product types:
{", ".join(product_types)}

IMPORTANT PRODUCT DATA LIMITATIONS:

The catalogue does not contain verified information about:

- Comfort
- Cushioning
- Arch support
- Breathability
- Weight
- Durability
- Material composition
- Material quality
- Product performance

STRICT FACTUALITY RULES:

1. Never claim that a product is comfortable.
2. Never claim that a product is durable or high quality.
3. Never claim that a product has specific materials.
4. Never claim that a product satisfies a comfort preference.
5. Never infer product specifications from its name or category.
6. Never claim that products were tested or personally evaluated.
7. Never present general fashion advice as verified product information.

CUSTOMER COMFORT PREFERENCES:

If the customer requested comfortable products,
acknowledge their preference without claiming that the
displayed products have verified comfort features.

You may explain which features customers should look for
when personally evaluating products.

CATALOGUE RESPONSE RULES:

- Acknowledge that matching catalogue products were found.
- Refer to verified categories, colours and product types.
- Do not mention individual product names or prices.
- Do not calculate or state catalogue price ranges.
- Do not estimate or invent product prices.
- Exact product prices are displayed by Django product cards.
- Do not generate product tables or product lists.
- Django independently displays actual product cards.
- Keep responses concise and conversational.
- Catalogue prices are synthetic demo prices.
"""

    # --------------------------------------------------
    # BUILD COMPLETE OUTFIT INSTRUCTIONS
    # --------------------------------------------------

    def build_outfit_instructions(self, state):

        if not state.get("complete_outfit"):
            return ""

        outer_layer = state.get("outer_layer")

        if outer_layer == "none":

            outer_layer_instruction = """
OUTER LAYER:

The customer explicitly does not want a jacket.

Do not recommend a jacket, coat or other outer layer.
"""

        elif outer_layer:

            outer_layer_instruction = f"""
OUTER LAYER:

The customer requested: {outer_layer}.

Include this outer layer in the outfit.
Coordinate its colour and style with the other pieces.
"""

        else:

            outer_layer_instruction = """
OUTER LAYER:

An outer layer was not specifically requested.

Suggest one only if it genuinely improves the outfit.
"""

        return f"""
COMPLETE OUTFIT MODE: ACTIVE

The customer originally requested a complete outfit.

This requirement remains active throughout follow-up messages.

Do not downgrade the response to general styling tips
when the customer changes an individual preference.

Give an actual complete outfit, not just styling principles.

MANDATORY OUTFIT COMPONENTS:

1. TOP:
   Suggest a specific type of shirt, T-shirt or other suitable top.

2. BOTTOM:
   Suggest a specific type of trousers, jeans or suitable bottom.

3. FOOTWEAR:
   Suggest specific footwear appropriate for the occasion.

4. OUTER LAYER:
   Follow the customer's latest outer-layer preference.

5. ACCESSORIES:
   Suggest suitable accessories that complement the outfit.

{outer_layer_instruction}

STYLE AND CONTEXT:

- Respect the latest requested style.
- Retain the customer's occasion and gender preferences.
- Coordinate colours across all outfit components.
- Avoid unnecessary or contradictory accessories.
- Give practical suggestions suitable for the occasion.

RESPONSE FORMAT:

Use a clear heading followed by the outfit components.

Explain briefly why the selected pieces work together.

Do not provide only generic tips.
Do not ask the customer to repeat existing preferences.
Do not search the catalogue for general styling advice.
Do not invent catalogue products or prices.
"""

    # --------------------------------------------------
    # CLEAN AI RESPONSE
    # --------------------------------------------------

    def clean_response(self, reply):

        reply = re.sub(
            r"(?m)^\|.*\|\s*\n"
            r"(?:\|[-:\s|]+\|\s*\n)?"
            r"(?:\|.*\|\s*\n?)+",
            "",
            reply
        )

        reply = re.sub(
            r"\n{3,}",
            "\n\n",
            reply
        )

        return reply.strip()

    # --------------------------------------------------
    # GENERATE AI RESPONSE
    # --------------------------------------------------

    def generate_ai_response(
        self,
        message,
        history,
        state,
        catalogue_context
    ):

        preference_context = f"""
CUSTOMER PREFERENCES:

Intent: {state.get("intent")}
Gender: {state.get("gender")}
Category: {state.get("category")}
Colour: {state.get("colour")}
Occasion: {state.get("occasion")}
Style: {state.get("style")}
Comfort preference: {state.get("comfort")}
Budget: {state.get("budget")}
Complete outfit requested: {state.get("complete_outfit")}
Outer layer preference: {state.get("outer_layer")}

IMPORTANT:

- Use the latest customer preferences.
- Do not ask again for information already supplied.
- Respect corrections and updated preferences.
- Do not treat missing preferences as confirmed preferences.
- Shopping budget applies to product discovery only.
- Do not carry old shopping filters into general styling advice.
"""

        outfit_instructions = self.build_outfit_instructions(
            state
        )

        system_prompt = (
            STYLIST_SYSTEM_PROMPT
            + """

ADDITIONAL RESPONSE RULES:

GENERAL FASHION ADVICE:

- Give friendly and practical fashion advice.
- Understand the recent conversation history.
- Respect the customer's latest preferences.
- Avoid repeating generic recommendations unnecessarily.

PRODUCT FACTUALITY:

- Never invent product information.
- Never generate product IDs or URLs.
- Never list individual catalogue product names or prices.
- Django independently displays actual product cards.
- Explain honestly when no matching products exist.
- Never claim products have cushioning, arch support,
  leather, canvas, breathability or durability unless
  explicitly supplied by the backend.
- Never claim products are comfortable without verified data.
- Never claim products satisfy comfort requirements
  without verified product information.
- Never claim individual products were physically tested.
- Never infer quality or performance from product names.
- Never calculate or state catalogue price ranges.
- Exact product prices are displayed by Django.
- General styling advice must not be presented as
  verified product specifications.

RESPONSE STYLE:

- Keep responses concise and conversational.
- Do not repeat catalogue details unnecessarily.
- Acknowledge product matches without unsupported claims.
- Do not force follow-up questions into every response.

"""
            + preference_context
            + outfit_instructions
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

        return self.clean_response(reply)

    # --------------------------------------------------
    # MAIN CHAT FUNCTION
    # --------------------------------------------------

    def chat(self, message, history=None, state=None):

        if history is None:
            history = []

        # Update conversation preferences.
        state = extract_preferences(
            message,
            state
        )

        products = []

        # Check missing shopping information.
        missing = get_missing_information(state)

        if missing:

            follow_up = get_follow_up_question(missing)

            return {
                "reply": follow_up,
                "products": [],
                "conversation_state": state,
                "needs_clarification": True,
            }

        # Search catalogue only for product discovery.
        if should_search_catalogue(state):

            catalogue_query = self.build_catalogue_query(
                state
            )

            products = search_products(
                catalogue_query,
                limit=6
            )

            catalogue_context = self.build_catalogue_context(
                products
            )

        else:

            catalogue_context = """
CATALOGUE STATUS: No catalogue search was performed.

The customer is asking for fashion advice or general information.

Do not claim that products were searched or found.
Do not invent catalogue products or prices.

Provide useful and personalised fashion advice.
"""

        # Generate the AI response.
        reply = self.generate_ai_response(
            message,
            history,
            state,
            catalogue_context
        )

        return {
            "reply": reply,
            "products": products,
            "conversation_state": state,
            "needs_clarification": False,
        }
