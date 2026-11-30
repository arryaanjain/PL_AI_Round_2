from __future__ import annotations

from pathlib import Path

import pytest

try:
    from api.agent import PortfolioAgent
    from api.database import initialize_database, validate_read_only_sql
    from api.tools import exposure_calculator
except ModuleNotFoundError:
    from agent import PortfolioAgent
    from database import initialize_database, validate_read_only_sql
    from tools import exposure_calculator


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return initialize_database(tmp_path / "portfolio.db")


def test_count_portfolios(db_path: Path) -> None:
    result = PortfolioAgent(db_path=db_path).answer_question(
        "How many portfolios do we have in total?"
    )
    assert result["tool"] == "sql_query"
    assert result["rows"] == [{"portfolio_count": 13}]


def test_exposure_uses_equities_only(db_path: Path) -> None:
    result = exposure_calculator("Tech Innovation Fund", db_path)
    assert result["portfolio_name"] == "Tech Innovation Fund"
    assert result["exposures"]
    assert all(item["sector"] for item in result["exposures"])


def test_excel_sheets_question_lists_available_tables(db_path: Path) -> None:
    result = PortfolioAgent(db_path=db_path).answer_question("what excel sheets are there")
    assert result["tool"] == "sql_query"
    assert {row["sheet_name"] for row in result["rows"]} == {
        "benchmarks",
        "historical_prices",
        "holdings",
        "portfolio_performance",
        "portfolios",
        "risk_metrics",
        "sectors",
        "securities",
        "transactions",
    }


@pytest.mark.parametrize(
    "sql",
    ["DELETE FROM portfolios", "SELECT * FROM portfolios; DROP TABLE portfolios", "PRAGMA tables"],
)
def test_sql_policy_rejects_unsafe_statements(sql: str) -> None:
    with pytest.raises(ValueError):
        validate_read_only_sql(sql)
