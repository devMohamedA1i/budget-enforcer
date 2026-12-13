import pytest

from agent_budget_enforcer import Budget, BudgetExceededError, BudgetGovernor, estimate_cost
from agent_budget_enforcer.cli import main


def test_cost_and_consume():
    assert estimate_cost("cheap", 1000, 1000) == pytest.approx(0.001)
    governor = BudgetGovernor(Budget(max_tokens=10000, max_usd=1.0))
    snap = governor.consume(100, 50)
    assert snap["tokens_used"] == 150
    assert snap["usd_used"] > 0


def test_token_budget_blocks():
    governor = BudgetGovernor(Budget(max_tokens=100, max_usd=100))
    with pytest.raises(BudgetExceededError):
        governor.consume(60, 60)


def test_usd_budget_blocks():
    governor = BudgetGovernor(Budget(max_tokens=10**9, max_usd=0.001), model="expensive")
    with pytest.raises(BudgetExceededError):
        governor.consume(1000, 1000)


def test_nested_scope_merges_usage():
    governor = BudgetGovernor(Budget(max_tokens=10000, max_usd=10))
    governor.consume(10, 10)
    governor.child(Budget(max_tokens=10000, max_usd=10))
    governor.consume(5, 5)
    governor.pop()
    assert governor.snapshot()["tokens_used"] == 30


def test_cli_blocked(capsys):
    assert (
        main(
            [
                "--input-tokens",
                "1000",
                "--output-tokens",
                "1000",
                "--calls",
                "5",
                "--max-usd",
                "0.01",
            ]
        )
        == 2
    )
