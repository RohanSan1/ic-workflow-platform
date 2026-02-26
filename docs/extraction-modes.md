# Extraction Modes (Heuristic / Ollama / HuggingFace)

## Shared sample input
```text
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
```

## 1) Heuristic mode (`AI_PROVIDER=heuristic`)
Deterministic rules, no external API.

Example output (excerpt):
```json
{
  "provider": "heuristic",
  "extracted_data": {
    "company_name": "NovaGrid",
    "funding_amount": 12000000,
    "pre_money_valuation": 90000000,
    "customer_count": 85
  }
}
```

## 2) Ollama mode (`AI_PROVIDER=ollama`)
Local model call first; falls back to heuristic on error/timeouts.

Example output (excerpt):
```json
{
  "provider": "ollama",
  "extracted_data": {
    "company_name": "NovaGrid",
    "funding_amount": 12000000
  }
}
```

## 3) Hugging Face mode (`AI_PROVIDER=huggingface`)
Uses free-tier token in `AI_API_KEY`; falls back to heuristic when unavailable.

Example output (excerpt):
```json
{
  "provider": "huggingface",
  "extracted_data": {
    "company_name": "NovaGrid",
    "funding_amount": 12000000
  }
}
```

## Determinism and test coverage
Unit tests:
- `tests/unit/test_extraction_modes.py`

These tests validate:
- deterministic heuristic extraction
- Ollama path selection when model output is present
- HuggingFace fallback to heuristic when token is not configured
