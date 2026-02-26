from __future__ import annotations

import json
from typing import Any

from loguru import logger
from openai import OpenAI


class LLMDataExtractor:
    """Extract structured investment data from unstructured text."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.model = model
        self.client = OpenAI(api_key=api_key) if api_key else None

    def extract_deal_metrics(self, document_text: str, document_type: str) -> dict[str, Any]:
        if self.client is None:
            return {"extracted_data": {}, "confidence": 0.0, "error": "OPENAI_API_KEY not configured"}

        schema = self._schema_for_type(document_type)
        prompt = self._build_extraction_prompt(document_text, schema)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert investment analyst. Extract requested data points with high accuracy. "
                            "Return only valid JSON."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            extracted = json.loads(response.choices[0].message.content or "{}")
            confidence = self._calculate_confidence(extracted)
            return {"extracted_data": extracted, "confidence": confidence, "model_used": self.model}
        except Exception as exc:
            logger.exception("LLM extraction failed")
            return {"extracted_data": {}, "confidence": 0.0, "error": str(exc)}

    def extract_investment_thesis(self, document_text: str) -> dict[str, Any]:
        if self.client is None:
            return {}

        prompt = (
            "Analyze this investment document and return JSON with keys: "
            "thesis, opportunities (array), risks (array), competitive_advantages (array).\n\n"
            f"DOCUMENT:\n{document_text[:50000]}"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an investment analyst."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            return json.loads(response.choices[0].message.content or "{}")
        except Exception as exc:
            logger.exception("Thesis extraction failed")
            return {"error": str(exc)}

    def _schema_for_type(self, document_type: str) -> dict[str, str]:
        schemas: dict[str, dict[str, str]] = {
            "pitch_deck": {
                "company_name": "string",
                "industry": "string",
                "founding_year": "integer",
                "funding_round": "string",
                "funding_amount": "number",
                "pre_money_valuation": "number",
                "revenue_current": "number",
                "gross_margin_pct": "percentage",
                "customer_count": "integer",
                "market_size_tam": "number",
                "competitors": "array",
                "risks_mentioned": "array",
            },
            "financial_statements": {
                "fiscal_year": "integer",
                "revenue": "number",
                "gross_profit": "number",
                "ebitda": "number",
                "net_income": "number",
                "cash_and_equivalents": "number",
                "operating_cash_flow": "number",
                "free_cash_flow": "number",
            },
            "offering_memo": {
                "fund_name": "string",
                "fund_type": "string",
                "target_fund_size": "number",
                "management_fee_pct": "percentage",
                "carried_interest_pct": "percentage",
                "hurdle_rate_pct": "percentage",
                "investment_period_years": "integer",
                "fund_term_years": "integer",
                "target_returns_irr": "percentage",
                "strategy": "string",
            },
        }
        return schemas.get(
            document_type,
            {
                "entity_name": "string",
                "document_date": "date",
                "key_financial_figures": "array",
                "important_dates": "array",
                "parties_involved": "array",
                "main_topics": "array",
            },
        )

    def _build_extraction_prompt(self, text: str, schema: dict[str, str]) -> str:
        max_chars = 100000
        clipped = text[:max_chars]
        schema_json = json.dumps(schema, indent=2)
        return (
            "Extract the following data points from this document and return only JSON matching this schema.\n\n"
            f"SCHEMA:\n{schema_json}\n\n"
            "Rules:\n"
            "- Use exact values when available\n"
            "- Use null when missing\n"
            "- Use numeric values for numbers\n"
            "- Use percentage numbers as plain values (15 for 15%)\n"
            "- If uncertain, return null\n\n"
            f"DOCUMENT TEXT:\n{clipped}"
        )

    def _calculate_confidence(self, extracted_data: dict[str, Any]) -> float:
        if not extracted_data:
            return 0.0
        total_fields = len(extracted_data)
        filled_fields = sum(1 for value in extracted_data.values() if value not in (None, "", [], {}))
        return filled_fields / total_fields
