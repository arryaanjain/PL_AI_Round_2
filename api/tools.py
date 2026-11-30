"""Tools exposed to the portfolio agent."""

from __future__ import annotations

from pathlib import Path
from typing import Any

if __package__:
    from .database import DEFAULT_DB_PATH, connect, run_read_only_query
else:
    from database import DEFAULT_DB_PATH, connect, run_read_only_query


def sql_query(sql: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Run a safe read-only SQL query."""
    return run_read_only_query(sql, db_path)


def exposure_calculator(
    portfolio_name: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Sum equity holding weights by sector, explicitly excluding bonds."""
    query = """
        SELECT
            p.portfolio_name,
            sec.sector_name,
            SUM(h.current_weight) AS sector_weight
        FROM portfolios AS p
        JOIN holdings AS h ON h.portfolio_id = p.portfolio_id
        JOIN securities AS s ON s.security_id = h.security_id
        JOIN sectors AS sec ON sec.sector_id = s.sector_id
        WHERE LOWER(p.portfolio_name) = LOWER(?)
          AND s.asset_type = 'Stock'
        GROUP BY p.portfolio_name, sec.sector_id, sec.sector_name
        ORDER BY sector_weight DESC, sec.sector_name
    """
    with connect(db_path) as connection:
        rows = connection.execute(query, (portfolio_name,)).fetchall()

    if not rows:
        raise ValueError(f"No equity holdings found for portfolio '{portfolio_name}'.")

    exposures = [
        {
            "sector": row["sector_name"],
            "weight": round(float(row["sector_weight"]), 6),
            "percentage": round(float(row["sector_weight"]) * 100, 2),
        }
        for row in rows
    ]
    return {
        "portfolio_name": rows[0]["portfolio_name"],
        "exposures": exposures,
        "total_equity_weight": round(sum(item["weight"] for item in exposures), 6),
    }


def list_portfolio_names(db_path: Path | str = DEFAULT_DB_PATH) -> list[str]:
    """Return portfolio names for entity resolution."""
    with connect(db_path) as connection:
        rows = connection.execute(
            "SELECT portfolio_name FROM portfolios ORDER BY portfolio_name"
        ).fetchall()
    return [str(row["portfolio_name"]) for row in rows]
