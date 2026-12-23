# services/llm_service.py
# Tries OpenAI if a key exists.
# If there is no key, or OpenAI says "no credits" (429), we answer locally for free.
# Local answers use ONLY ReportService.snapshot() — same data the LLM would see.

import json

from config import OPENAI_API_KEY, OPENAI_MODEL
from services.report_service import ReportService


class LLMService:
    def __init__(self, report_service: ReportService):
        self.report_service = report_service

    def ask(self, question: str) -> str:
        question = (question or "").strip()
        if not question:
            return "Please ask a question about inventory, sales, or finances."

        data = self.report_service.snapshot()

        # No key → skip the internet completely.
        if not OPENAI_API_KEY:
            return self._local_answer(question, data)

        try:
            from openai import OpenAI

            client = OpenAI(api_key=OPENAI_API_KEY)
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                temperature=0.2,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a business analyst for a small shop. "
                            "Answer only from the JSON data. Be concise. "
                            "If the data cannot answer the question, say so."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Business data:\n{json.dumps(data, indent=2)}\n\n"
                            f"Question: {question}"
                        ),
                    },
                ],
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:
            text = str(exc)
            # 429 / no credits → still give a useful answer from our database.
            if "429" in text or "credit" in text.lower() or "quota" in text.lower():
                return (
                    "(OpenAI has no credits, so this answer is from your local data.)\n\n"
                    + self._local_answer(question, data)
                )
            return f"LLM request failed: {exc}"

    def _local_answer(self, question: str, data: dict) -> str:
        """
        Very simple keyword matching. Good enough for a student project
        and for demoing 'natural language questions about the shop'.
        """
        q = question.lower()
        profit = data["gross_profit"]
        revenue = data["revenue"]
        cogs = data["cogs"]
        stock_value = data["inventory_value"]
        low = data["low_stock"]

        if "profit" in q:
            return f"Gross profit is {profit:.2f} (revenue {revenue:.2f} minus COGS {cogs:.2f})."

        if "revenue" in q or "sales" in q:
            return f"You have {data['sales_count']} sale(s). Revenue is {revenue:.2f}."

        if "cogs" in q or "cost of goods" in q:
            return f"Cost of goods sold (COGS) is {cogs:.2f}."

        if "purchase" in q or "spend" in q:
            return (
                f"You have {data['purchase_count']} purchase(s). "
                f"Total spend is {data['purchase_spend']:.2f}."
            )

        if "low" in q or "reorder" in q or "stock" in q:
            if not low:
                extra = " No items are at or below reorder level."
            else:
                lines = ", ".join(f"{i['sku']} ({i['qty']})" for i in low)
                extra = f" Low stock: {lines}."
            if "low" in q or "reorder" in q:
                return extra.strip()
            return f"Inventory value at cost is {stock_value:.2f}.{extra}"

        if "inventor" in q or "value" in q:
            return f"Inventory value at cost is {stock_value:.2f}."

        if "product" in q:
            return f"You have {data['product_count']} product(s) in the catalog."

        # Default: a short summary if we do not recognise the question.
        low_txt = "none" if not low else ", ".join(i["sku"] for i in low)
        return (
            "I can answer from your shop data. Try asking about profit, revenue, "
            "purchases, inventory, or low stock.\n"
            f"Snapshot: revenue {revenue:.2f}, profit {profit:.2f}, "
            f"stock value {stock_value:.2f}, low stock: {low_txt}."
        )