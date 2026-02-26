from __future__ import annotations

from src.extraction.llm_extractor import LLMDataExtractor


SAMPLE_PITCH_TEXT = """
Company: NovaGrid
Industry: Grid Software
Funding round: Series B
Funding amount: $12M
Pre-money valuation: $90M
Revenue: $4.2M
Gross margin: 72%
Customers: 85
TAM: $6.5B
Risk: Customer concentration in top 3 accounts.
Opportunity: Utility digitization tailwind.
"""


def test_heuristic_mode_extracts_repeatable_metrics() -> None:
    extractor = LLMDataExtractor(provider="heuristic")
    payload = extractor.extract_deal_metrics(SAMPLE_PITCH_TEXT, "pitch_deck")

    assert payload["provider"] == "heuristic"
    assert payload["extracted_data"]["company_name"] == "NovaGrid"
    assert payload["extracted_data"]["funding_amount"] == 12_000_000
    assert payload["extracted_data"]["customer_count"] == 85


def test_ollama_mode_uses_model_output_when_available(monkeypatch) -> None:
    extractor = LLMDataExtractor(provider="ollama", model="llama3.1:8b")

    def fake_extract_with_ollama(text: str, schema: dict[str, str]) -> dict[str, object]:
        assert "company_name" in schema
        return {"company_name": "OllamaCo", "funding_amount": 5000000}

    monkeypatch.setattr(extractor, "_extract_with_ollama", fake_extract_with_ollama)

    payload = extractor.extract_deal_metrics(SAMPLE_PITCH_TEXT, "pitch_deck")
    assert payload["provider"] == "ollama"
    assert payload["extracted_data"]["company_name"] == "OllamaCo"


def test_huggingface_mode_without_api_key_falls_back_to_heuristic() -> None:
    extractor = LLMDataExtractor(provider="huggingface", api_key="")
    payload = extractor.extract_deal_metrics(SAMPLE_PITCH_TEXT, "pitch_deck")

    assert payload["provider"] == "heuristic"
    assert payload["extracted_data"]["company_name"] == "NovaGrid"
