from __future__ import annotations

import json
import re
from typing import Any

import httpx
from loguru import logger


class LLMDataExtractor:
    """Free-first extractor.

    Providers:
    - heuristic: no API key required
    - ollama: local model runtime, no API key required
    - huggingface: free-tier API token supported
    """

    def __init__(
        self,
        provider: str = "heuristic",
        model: str = "llama3.1:8b",
        api_key: str = "",
        ollama_base_url: str = "http://localhost:11434",
        huggingface_model: str = "HuggingFaceH4/zephyr-7b-beta",
    ):
        self.provider = (provider or "heuristic").strip().lower()
        self.model = model
        self.api_key = api_key
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.huggingface_model = huggingface_model

    def extract_deal_metrics(self, document_text: str, document_type: str) -> dict[str, Any]:
        schema = self._schema_for_type(document_type)

        if self.provider == "ollama":
            extracted = self._extract_with_ollama(document_text, schema)
            if extracted:
                normalized = self._normalize_schema_output(extracted, schema)
                return {
                    "extracted_data": normalized,
                    "confidence": self._calculate_confidence(normalized),
                    "provider": "ollama",
                }

        if self.provider == "huggingface" and self.api_key:
            extracted = self._extract_with_huggingface(document_text, schema)
            if extracted:
                normalized = self._normalize_schema_output(extracted, schema)
                return {
                    "extracted_data": normalized,
                    "confidence": self._calculate_confidence(normalized),
                    "provider": "huggingface",
                }

        heuristic = self._extract_with_rules(document_text, schema)
        return {
            "extracted_data": heuristic,
            "confidence": self._calculate_confidence(heuristic),
            "provider": "heuristic",
        }

    def extract_investment_thesis(self, document_text: str) -> dict[str, Any]:
        if self.provider == "ollama":
            extracted = self._extract_thesis_with_ollama(document_text)
            if extracted:
                return extracted

        if self.provider == "huggingface" and self.api_key:
            extracted = self._extract_thesis_with_huggingface(document_text)
            if extracted:
                return extracted

        return self._extract_thesis_with_rules(document_text)

    def _extract_with_ollama(self, text: str, schema: dict[str, str]) -> dict[str, Any]:
        prompt = self._build_extraction_prompt(text, schema)
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        try:
            with httpx.Client(timeout=45) as client:
                response = client.post(f"{self.ollama_base_url}/api/generate", json=payload)
                response.raise_for_status()
            content = response.json().get("response", "")
            parsed = self._parse_jsonish(content)
            return parsed if isinstance(parsed, dict) else {}
        except Exception as exc:
            logger.warning("Ollama extraction fallback to heuristic: %s", exc)
            return {}

    def _extract_with_huggingface(self, text: str, schema: dict[str, str]) -> dict[str, Any]:
        prompt = self._build_extraction_prompt(text, schema)
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 700,
                "temperature": 0.1,
                "return_full_text": False,
            },
        }
        try:
            with httpx.Client(timeout=60) as client:
                response = client.post(
                    f"https://api-inference.huggingface.co/models/{self.huggingface_model}",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
            data = response.json()
            generated_text = ""
            if isinstance(data, list) and data:
                generated_text = data[0].get("generated_text", "")
            elif isinstance(data, dict):
                generated_text = data.get("generated_text", "")
            parsed = self._parse_jsonish(generated_text)
            return parsed if isinstance(parsed, dict) else {}
        except Exception as exc:
            logger.warning("HuggingFace extraction fallback to heuristic: %s", exc)
            return {}

    def _extract_thesis_with_ollama(self, text: str) -> dict[str, Any]:
        prompt = self._thesis_prompt(text)
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        try:
            with httpx.Client(timeout=45) as client:
                response = client.post(f"{self.ollama_base_url}/api/generate", json=payload)
                response.raise_for_status()
            parsed = self._parse_jsonish(response.json().get("response", ""))
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    def _extract_thesis_with_huggingface(self, text: str) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "inputs": self._thesis_prompt(text),
            "parameters": {
                "max_new_tokens": 500,
                "temperature": 0.2,
                "return_full_text": False,
            },
        }
        try:
            with httpx.Client(timeout=60) as client:
                response = client.post(
                    f"https://api-inference.huggingface.co/models/{self.huggingface_model}",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
            data = response.json()
            generated_text = ""
            if isinstance(data, list) and data:
                generated_text = data[0].get("generated_text", "")
            elif isinstance(data, dict):
                generated_text = data.get("generated_text", "")
            parsed = self._parse_jsonish(generated_text)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    def _extract_with_rules(self, text: str, schema: dict[str, str]) -> dict[str, Any]:
        output: dict[str, Any] = {key: None for key in schema.keys()}
        lowered = text.lower()

        scalar_patterns = {
            "company_name": r"(?:company|issuer|borrower)\s*[:\-]\s*([^\n,]+)",
            "fund_name": r"(?:fund\s*name)\s*[:\-]\s*([^\n,]+)",
            "industry": r"(?:industry|sector)\s*[:\-]\s*([^\n,]+)",
            "strategy": r"(?:strategy)\s*[:\-]\s*([^\n,]+)",
            "funding_round": r"(?:round)\s*[:\-]\s*([^\n,]+)",
        }

        numeric_keyword_map = {
            "funding_amount": ["funding", "raise", "capital"],
            "pre_money_valuation": ["pre-money", "premoney", "valuation"],
            "revenue_current": ["revenue", "sales"],
            "gross_margin_pct": ["gross margin"],
            "customer_count": ["customers", "customer count"],
            "market_size_tam": ["tam", "total addressable market"],
            "ebitda": ["ebitda"],
            "net_income": ["net income", "profit"],
            "operating_cash_flow": ["operating cash flow"],
            "free_cash_flow": ["free cash flow"],
            "target_fund_size": ["target fund size", "fund size"],
            "management_fee_pct": ["management fee"],
            "carried_interest_pct": ["carry", "carried interest"],
            "hurdle_rate_pct": ["hurdle"],
            "target_returns_irr": ["irr", "target return"],
        }

        for key, pattern in scalar_patterns.items():
            if key in output:
                match = re.search(pattern, text, flags=re.IGNORECASE)
                if match:
                    output[key] = match.group(1).strip()

        for key, keywords in numeric_keyword_map.items():
            if key not in output:
                continue
            value = self._find_number_near_keywords(text, lowered, keywords)
            if value is not None:
                output[key] = value

        if "fiscal_year" in output:
            match = re.search(r"\b(20\d{2})\b", text)
            if match:
                output["fiscal_year"] = int(match.group(1))

        for key in output.keys():
            if key.startswith("competitors"):
                output[key] = self._extract_list_from_section(text, ["competitor", "competition"], limit=6)
            if key.endswith("risks_mentioned"):
                output[key] = self._extract_list_from_section(text, ["risk", "challenge", "concern"], limit=6)

        return output

    def _extract_thesis_with_rules(self, text: str) -> dict[str, Any]:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        thesis = " ".join(sentences[:2]) if sentences else "Insufficient textual context to infer thesis."

        opportunities = self._extract_list_from_section(
            text,
            ["opportunity", "growth", "upside", "tailwind", "expansion"],
            limit=5,
        )
        risks = self._extract_list_from_section(
            text,
            ["risk", "downside", "challenge", "uncertainty", "threat"],
            limit=5,
        )
        advantages = self._extract_list_from_section(
            text,
            ["advantage", "moat", "defensible", "differentiated", "proprietary"],
            limit=4,
        )

        if not opportunities:
            opportunities = ["Revenue growth potential", "Market expansion opportunity"]
        if not risks:
            risks = ["Execution risk", "Market risk"]
        if not advantages:
            advantages = ["Category focus", "Operational leverage potential"]

        return {
            "thesis": thesis,
            "opportunities": opportunities,
            "risks": risks,
            "competitive_advantages": advantages,
            "provider": "heuristic",
        }

    def _extract_list_from_section(self, text: str, keywords: list[str], limit: int = 5) -> list[str]:
        lines = [line.strip(" -•\t") for line in text.splitlines() if line.strip()]
        items: list[str] = []
        for line in lines:
            lowered = line.lower()
            if any(keyword in lowered for keyword in keywords):
                items.append(line)
            if len(items) >= limit:
                break
        deduped: list[str] = []
        seen: set[str] = set()
        for item in items:
            token = item.lower()
            if token not in seen:
                deduped.append(item)
                seen.add(token)
        return deduped[:limit]

    def _find_number_near_keywords(self, text: str, lowered: str, keywords: list[str]) -> float | None:
        for keyword in keywords:
            pattern = re.compile(re.escape(keyword), flags=re.IGNORECASE)
            for key_match in pattern.finditer(text):
                after = text[key_match.end() : key_match.end() + 120]
                match_after = re.search(r"[:=\-]?\s*([$]?\d[\d,]*(?:\.\d+)?\s*[kKmMbB%]?)", after)
                if match_after:
                    parsed = self._parse_number(match_after.group(1))
                    if parsed is not None:
                        return parsed

                line_end = text.find("\n", key_match.start())
                if line_end == -1:
                    line_end = len(text)
                line = text[key_match.start() : line_end]
                line_match = re.search(r"([$]?\d[\d,]*(?:\.\d+)?\s*[kKmMbB%]?)", line)
                if line_match:
                    parsed = self._parse_number(line_match.group(1))
                    if parsed is not None:
                        return parsed
        return None

    def _parse_number(self, token: str) -> float | None:
        cleaned = token.strip().replace("$", "").replace(",", "")
        multiplier = 1.0
        if cleaned.endswith("%"):
            cleaned = cleaned[:-1]
        elif cleaned.lower().endswith("k"):
            cleaned = cleaned[:-1]
            multiplier = 1_000.0
        elif cleaned.lower().endswith("m"):
            cleaned = cleaned[:-1]
            multiplier = 1_000_000.0
        elif cleaned.lower().endswith("b"):
            cleaned = cleaned[:-1]
            multiplier = 1_000_000_000.0

        try:
            return float(cleaned) * multiplier
        except ValueError:
            return None

    def _normalize_schema_output(self, raw: dict[str, Any], schema: dict[str, str]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for key in schema.keys():
            normalized[key] = raw.get(key)
        return normalized

    def _parse_jsonish(self, raw_text: str) -> Any:
        raw_text = (raw_text or "").strip()
        if not raw_text:
            return {}
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError:
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start != -1 and end != -1 and end > start:
                fragment = raw_text[start : end + 1]
                try:
                    return json.loads(fragment)
                except json.JSONDecodeError:
                    return {}
            return {}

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
        max_chars = 25000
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

    def _thesis_prompt(self, text: str) -> str:
        return (
            "Analyze this investment document and return valid JSON with keys: "
            "thesis, opportunities (array), risks (array), competitive_advantages (array).\n\n"
            f"DOCUMENT:\n{text[:20000]}"
        )

    def _calculate_confidence(self, extracted_data: dict[str, Any]) -> float:
        if not extracted_data:
            return 0.0
        total_fields = len(extracted_data)
        filled_fields = sum(1 for value in extracted_data.values() if value not in (None, "", [], {}))
        return filled_fields / total_fields
