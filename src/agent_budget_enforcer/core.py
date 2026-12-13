"""Hard token, USD, and wall-clock budget governor."""

from __future__ import annotations

import time
from dataclasses import dataclass, field


class BudgetExceededError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class Budget:
    max_tokens: int = 100_000
    max_usd: float = 10.0
    max_seconds: float = 600.0


@dataclass
class Usage:
    tokens: int = 0
    usd: float = 0.0
    started_at: float = field(default_factory=time.time)

    def to_dict(self):
        return {"tokens": self.tokens, "usd": round(self.usd, 6)}


DEFAULT_PRICES = {
    "default": {"input": 0.003, "output": 0.015},
    "cheap": {"input": 0.0002, "output": 0.0008},
    "expensive": {"input": 0.015, "output": 0.075},
}


def estimate_cost(model, input_tokens, output_tokens, prices=None):
    table = (prices or DEFAULT_PRICES).get(model, DEFAULT_PRICES["default"])
    return (int(input_tokens) * table["input"] + int(output_tokens) * table["output"]) / 1000


class BudgetGovernor:
    def __init__(self, budget=None, model="default", prices=None, clock=time.time):
        self.budget = budget or Budget()
        self.model = model
        self.prices = prices
        self.clock = clock
        self._stack: list[Usage] = [Usage(started_at=self.clock())]

    @property
    def current(self):
        return self._stack[-1]

    @property
    def depth(self):
        return len(self._stack)

    def child(self, budget=None):
        parent = self.current
        child = Usage(tokens=parent.tokens, usd=parent.usd, started_at=parent.started_at)
        child._budget = budget or self.budget
        self._stack.append(child)
        return self

    def pop(self):
        if len(self._stack) <= 1:
            raise RuntimeError("cannot pop the root budget scope")
        child = self._stack.pop()
        parent = self.current
        parent.tokens = child.tokens
        parent.usd = child.usd
        parent.started_at = min(parent.started_at, child.started_at)
        return child

    def check(self, input_tokens=0, output_tokens=0, model=None):
        usage = self.current
        elapsed = self.clock() - usage.started_at
        added_cost = estimate_cost(model or self.model, input_tokens, output_tokens, self.prices)
        projected_tokens = usage.tokens + int(input_tokens) + int(output_tokens)
        projected_usd = usage.usd + added_cost
        budget = getattr(usage, "_budget", self.budget)
        if elapsed > budget.max_seconds:
            raise BudgetExceededError(
                f"wall-clock budget exceeded: {elapsed:.1f}s > {budget.max_seconds}s"
            )
        if projected_tokens > budget.max_tokens:
            raise BudgetExceededError(
                f"token budget exceeded: {projected_tokens} > {budget.max_tokens}"
            )
        if projected_usd > budget.max_usd:
            raise BudgetExceededError(
                f"USD budget exceeded: {projected_usd:.4f} > {budget.max_usd:.4f}"
            )
        return {
            "projected_tokens": projected_tokens,
            "projected_usd": projected_usd,
            "elapsed_s": elapsed,
        }

    def consume(self, input_tokens=0, output_tokens=0, model=None):
        self.check(input_tokens, output_tokens, model=model)
        usage = self.current
        usage.tokens += int(input_tokens) + int(output_tokens)
        usage.usd += estimate_cost(model or self.model, input_tokens, output_tokens, self.prices)
        return self.snapshot()

    def snapshot(self):
        usage = self.current
        budget = getattr(usage, "_budget", self.budget)
        return {
            "tokens_used": usage.tokens,
            "usd_used": round(usage.usd, 6),
            "elapsed_s": round(self.clock() - usage.started_at, 3),
            "remaining_tokens": max(0, budget.max_tokens - usage.tokens),
            "remaining_usd": round(max(0.0, budget.max_usd - usage.usd), 6),
            "depth": len(self._stack),
        }
