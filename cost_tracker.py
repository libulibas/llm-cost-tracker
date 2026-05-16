"""llm-cost-tracker — track token usage & cost across many Claude calls.

Wrap your Anthropic client with TrackedClient (drop-in for .messages.create);
every call's input/output tokens and dollar cost are recorded. Print or export
a summary report at the end.
"""
import json
import os
from collections import defaultdict
from dataclasses import dataclass, field

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# USD per 1M tokens (input, output). Update as pricing changes.
PRICING = {
    "claude-sonnet-4-20250514": (3.00, 15.00),
    "claude-haiku-4-5-20251001": (1.00, 5.00),
    "claude-opus-4-7": (15.00, 75.00),
}
DEFAULT_PRICE = (3.00, 15.00)


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class CostTracker:
    by_model: dict = field(default_factory=lambda: defaultdict(Usage))

    def record(self, model: str, in_tok: int, out_tok: int) -> float:
        cin, cout = PRICING.get(model, DEFAULT_PRICE)
        cost = in_tok / 1e6 * cin + out_tok / 1e6 * cout
        u = self.by_model[model]
        u.calls += 1
        u.input_tokens += in_tok
        u.output_tokens += out_tok
        u.cost_usd += cost
        return cost

    def totals(self) -> Usage:
        t = Usage()
        for u in self.by_model.values():
            t.calls += u.calls
            t.input_tokens += u.input_tokens
            t.output_tokens += u.output_tokens
            t.cost_usd += u.cost_usd
        return t

    def report(self) -> str:
        lines = ["=" * 60, "LLM COST REPORT", "=" * 60]
        for model, u in self.by_model.items():
            lines.append(
                f"{model}\n  calls={u.calls}  in={u.input_tokens}  "
                f"out={u.output_tokens}  cost=${u.cost_usd:.4f}")
        t = self.totals()
        lines += ["-" * 60,
                  f"TOTAL  calls={t.calls}  in={t.input_tokens}  "
                  f"out={t.output_tokens}  cost=${t.cost_usd:.4f}", "=" * 60]
        return "\n".join(lines)

    def export_json(self, path: str = "cost_report.json"):
        data = {m: vars(u) for m, u in self.by_model.items()}
        data["_total"] = vars(self.totals())
        json.dump(data, open(path, "w"), indent=2)
        return path


class TrackedClient:
    """Drop-in wrapper. Use tc.messages.create(...) exactly as the SDK."""

    def __init__(self, tracker: CostTracker | None = None,
                 api_key: str | None = None):
        self._client = Anthropic(
            api_key=api_key or os.environ["ANTHROPIC_API_KEY"])
        self.tracker = tracker or CostTracker()
        self.messages = _Messages(self)


class _Messages:
    def __init__(self, parent: "TrackedClient"):
        self._p = parent

    def create(self, **kwargs):
        resp = self._p._client.messages.create(**kwargs)
        u = resp.usage
        self._p.tracker.record(kwargs.get("model", ""),
                               u.input_tokens, u.output_tokens)
        return resp


if __name__ == "__main__":
    tc = TrackedClient()
    for q in ["Say hi in 3 words", "Name a color", "2+2?"]:
        tc.messages.create(model="claude-sonnet-4-20250514", max_tokens=20,
                           messages=[{"role": "user", "content": q}])
    print(tc.tracker.report())
    print("exported:", tc.tracker.export_json())
