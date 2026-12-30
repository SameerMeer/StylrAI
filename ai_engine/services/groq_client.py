import os

from groq import Groq
from dotenv import load_dotenv
from django.conf import settings


load_dotenv(settings.BASE_DIR / ".env")


class GroqService:

    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY is missing.")

        self.client = Groq(api_key=api_key)
        self.model = os.getenv("GROQ_MODEL")

        if not self.model:
            raise ValueError("GROQ_MODEL is missing from .env.")

    def generate_response(self, messages):

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=700,
        )

        return response.choices[0].message.content