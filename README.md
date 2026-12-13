# agent-budget-enforcer

Hard token, USD, and wall-clock budget governor across nested sub-agent calls.
Written in Python for agentic AI systems and MCP servers, it runs locally and its test suite is fully testable offline.

## Problem

Sub-agents multiply spend invisibly. This governor tracks tokens, estimated USD, and elapsed time in a scope stack so child agents consume the parent budget.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Simulate calls:

```bash
agent-budget-enforcer --input-tokens 1000 --output-tokens 500 --calls 3 --max-usd 1 --json
```

3. Govern nested calls:

```python
from agent_budget_enforcer import Budget, BudgetGovernor

governor = BudgetGovernor(Budget(max_tokens=100_000, max_usd=5.0))
governor.consume(1000, 500)
```

## Architecture

Pricing is per-1K-token by model with a default fallback. `check` projects a call before it runs; `consume` records it only if every budget still passes. Child scopes inherit usage and merge back on `pop`.

## Usage

CLI flags: `--input-tokens`, `--output-tokens`, `--calls`, `--max-tokens`, `--max-usd`, `--model`, and `--json`. Blocked runs exit `2`.

## License

Apache-2.0. See [LICENSE](LICENSE).
