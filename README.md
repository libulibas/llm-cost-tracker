# llm-cost-tracker

Tracks **token usage and API cost across multiple Claude calls** and prints (or
exports) a summary report. `TrackedClient` is a drop-in wrapper around the
Anthropic SDK — change one line and every call is metered.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env        # add ANTHROPIC_API_KEY
python cost_tracker.py
```

## Usage

```python
from cost_tracker import TrackedClient

tc = TrackedClient()                       # instead of Anthropic()
tc.messages.create(model="claude-sonnet-4-20250514", max_tokens=100,
                   messages=[{"role": "user", "content": "Hello"}])

print(tc.tracker.report())                 # per-model + total breakdown
tc.tracker.export_json("cost_report.json") # machine-readable export
```

## Report example

```
============================================================
LLM COST REPORT
============================================================
claude-sonnet-4-20250514
  calls=3  in=42  out=18  cost=$0.0004
------------------------------------------------------------
TOTAL  calls=3  in=42  out=18  cost=$0.0004
============================================================
```

## Notes

- Pricing table in `PRICING` (USD per 1M tokens) — update as prices change.
- Unknown models fall back to Sonnet pricing.
- Token counts come from the API's real `usage` field, not estimates.

## License

MIT
