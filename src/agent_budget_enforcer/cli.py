"""CLI for agent-budget-enforcer."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import Budget, BudgetGovernor


def build_parser():
    p = argparse.ArgumentParser(
        prog="agent-budget-enforcer", description="Simulate token/USD budget enforcement."
    )
    p.add_argument("--input-tokens", type=int, default=1000)
    p.add_argument("--output-tokens", type=int, default=500)
    p.add_argument("--calls", type=int, default=3)
    p.add_argument("--max-tokens", type=int, default=100000)
    p.add_argument("--max-usd", type=float, default=10.0)
    p.add_argument("--model", default="default")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    governor = BudgetGovernor(Budget(args.max_tokens, args.max_usd, 600), model=args.model)
    try:
        for _ in range(args.calls):
            governor.consume(args.input_tokens, args.output_tokens)
    except Exception as exc:
        print(
            json.dumps({"blocked": True, "error": str(exc), "usage": governor.snapshot()})
            if args.json
            else f"blocked: {exc}"
        )
        return 2
    print(json.dumps(governor.snapshot()) if args.json else governor.snapshot())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
