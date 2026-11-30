"""Gemini-backed portfolio agent with deterministic core analytics."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

if __package__:
    from .database import DEFAULT_DB_PATH
    from .tools import exposure_calculator, list_portfolio_names, sql_query
else:
    from database import DEFAULT_DB_PATH
    from tools import exposure_calculator, list_portfolio_names, sql_query


load_dotenv(Path(__file__).with_name(".env"))

SCHEMA_CONTEXT = """
sectors(sector_id, sector_name, sector_description, industry_group)
securities(security_id, symbol, company_name, asset_type, sector_id, market_cap,
  current_price, currency, exchange, country, listing_date, maturity_date, coupon_rate)
benchmarks(benchmark_id, benchmark_name, benchmark_symbol, benchmark_type, description, inception_date)
portfolios(portfolio_id, portfolio_name, creation_date, target_risk_level, total_aum,
  strategy_type, benchmark_index, status)
holdings(holding_id, portfolio_id, security_id, quantity, purchase_price, purchase_date,
  current_weight, cost_basis)
transactions(transaction_id, portfolio_id, security_id, transaction_type, quantity, price,
  transaction_date, fees, settlement_date, notes)
historical_prices(price_id, security_id, price_date, open_price, high_price, low_price,
  close_price, volume, adjusted_close)
portfolio_performance(performance_id, portfolio_id, performance_date, nav, total_return_1m,
  total_return_3m, total_return_6m, total_return_1y, volatility, sharpe_ratio, max_drawdown)
risk_metrics(risk_id, portfolio_id, calculation_date, var_95, var_99, cvar_95, beta,
  correlation_sp500, tracking_error, information_ratio, sortino_ratio)
""".strip()


class PortfolioAgent:
    """Choose an analytics tool and answer natural-language portfolio questions."""

    def __init__(
        self,
        db_path: Path | str = DEFAULT_DB_PATH,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    def answer_question(self, question: str) -> dict[str, Any]:
        """Resolve a question to a tool, execute it, and return structured output."""
        question = question.strip()
        if not question:
            raise ValueError("Question cannot be empty.")

        if self._is_exposure_question(question):
            portfolio_name = self._resolve_portfolio(question)
            if portfolio_name:
                return self._answer_exposure(portfolio_name)

        deterministic_sql = self._known_sql(question)
        if deterministic_sql:
            return self._answer_sql(deterministic_sql)

        decision = self._ask_gemini(question)
        if decision["tool"] == "exposure_calculator":
            portfolio_name = decision.get("portfolio_name") or self._resolve_portfolio(question)
            if not portfolio_name:
                raise ValueError("Gemini did not identify a valid portfolio name.")
            return self._answer_exposure(str(portfolio_name))
        return self._answer_sql(str(decision.get("sql", "")))

    @staticmethod
    def _is_exposure_question(question: str) -> bool:
        text = question.lower()
        return "sector exposure" in text or "exposure breakdown" in text

    def _resolve_portfolio(self, question: str) -> str | None:
        lowered = question.lower()
        for name in list_portfolio_names(self.db_path):
            aliases = {name.lower(), name.lower().removesuffix(" fund")}
            if any(alias in lowered for alias in aliases):
                return name
        return None

    @staticmethod
    def _known_sql(question: str) -> str | None:
        text = re.sub(r"[^a-z0-9]+", " ", question.lower()).strip()
        inventory_phrases = (
            "excel sheets",
            "available sheets",
            "what sheets",
            "which sheets",
            "available tables",
            "what tables",
            "which tables",
            "available datasets",
            "what datasets",
            "which datasets",
        )
        if any(phrase in text for phrase in inventory_phrases):
            return (
                "SELECT name AS sheet_name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )

        rules: list[tuple[tuple[str, ...], str]] = [
            (("how many portfolios",), "SELECT COUNT(*) AS portfolio_count FROM portfolios"),
            (("names", "active portfolios"), "SELECT portfolio_name FROM portfolios WHERE status = 'Active'"),
            (("securities", "technology sector"), "SELECT s.symbol, s.company_name FROM securities s JOIN sectors sec ON s.sector_id = sec.sector_id WHERE sec.sector_name = 'Technology'"),
            (("total assets under management", "high target risk"), "SELECT SUM(total_aum) AS total_aum FROM portfolios WHERE target_risk_level = 'High'"),
            (("top 5 holdings", "cost basis", "growth equity fund"), "SELECT h.holding_id, s.symbol, s.company_name, h.quantity, h.cost_basis FROM holdings h JOIN securities s ON h.security_id = s.security_id JOIN portfolios p ON h.portfolio_id = p.portfolio_id WHERE p.portfolio_name = 'Growth Equity Fund' ORDER BY h.cost_basis DESC LIMIT 5"),
            (("average current price", "each sector"), "SELECT sec.sector_name, AVG(s.current_price) AS avg_price FROM securities s JOIN sectors sec ON s.sector_id = sec.sector_id GROUP BY sec.sector_name ORDER BY avg_price DESC"),
            (("each portfolio", "technology sector holdings", "percentage"), "WITH portfolio_tech_value AS (SELECT p.portfolio_id, p.portfolio_name, SUM(h.quantity * s.current_price) AS tech_value FROM portfolios p JOIN holdings h ON p.portfolio_id = h.portfolio_id JOIN securities s ON h.security_id = s.security_id JOIN sectors sec ON s.sector_id = sec.sector_id WHERE sec.sector_name = 'Technology' GROUP BY p.portfolio_id, p.portfolio_name), portfolio_total_value AS (SELECT p.portfolio_id, SUM(h.quantity * s.current_price) AS total_value FROM portfolios p JOIN holdings h ON p.portfolio_id = h.portfolio_id JOIN securities s ON h.security_id = s.security_id GROUP BY p.portfolio_id) SELECT ptv.portfolio_name, ptv.tech_value, ptv2.total_value, ROUND((ptv.tech_value / ptv2.total_value) * 100, 2) AS tech_percentage FROM portfolio_tech_value ptv JOIN portfolio_total_value ptv2 ON ptv.portfolio_id = ptv2.portfolio_id ORDER BY tech_percentage DESC"),
            (("more than 5 different sectors", "diversification metrics"), "WITH portfolio_sector_count AS (SELECT p.portfolio_id, p.portfolio_name, COUNT(DISTINCT sec.sector_id) AS sector_count FROM portfolios p JOIN holdings h ON p.portfolio_id = h.portfolio_id JOIN securities s ON h.security_id = s.security_id JOIN sectors sec ON s.sector_id = sec.sector_id WHERE s.asset_type = 'Stock' GROUP BY p.portfolio_id, p.portfolio_name HAVING COUNT(DISTINCT sec.sector_id) > 5), portfolio_holdings_count AS (SELECT p.portfolio_id, COUNT(h.holding_id) AS total_holdings FROM portfolios p JOIN holdings h ON p.portfolio_id = h.portfolio_id GROUP BY p.portfolio_id) SELECT psc.portfolio_name, psc.sector_count, phc.total_holdings, ROUND(CAST(psc.sector_count AS REAL) / phc.total_holdings, 3) AS diversification_ratio FROM portfolio_sector_count psc JOIN portfolio_holdings_count phc ON psc.portfolio_id = phc.portfolio_id ORDER BY diversification_ratio DESC"),
        ]
        for required_phrases, sql in rules:
            if all(phrase in text for phrase in required_phrases):
                return sql
        return None

    def _ask_gemini(self, question: str) -> dict[str, Any]:
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            raise RuntimeError(
                "This question needs Gemini. Copy api/.env.example to api/.env and set GEMINI_API_KEY."
            )

        try:
            from google import genai

            client = genai.Client(api_key=self.api_key)
            prompt = f"""
You are a portfolio analytics tool router. Return JSON only.

Available tools:
1. sql_query: for database questions. Return {{"tool":"sql_query","sql":"..."}}.
   SQL must be one SQLite SELECT or WITH query and may only use the schema below.
2. exposure_calculator: for sector exposure/breakdown requests. Return
   {{"tool":"exposure_calculator","portfolio_name":"exact name"}}.
   This tool already excludes bonds; do not reproduce it with SQL.

Schema:
{SCHEMA_CONTEXT}

Question: {question}
""".strip()
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0},
            )
            decision = json.loads(response.text or "{}")
        except (ImportError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Gemini returned an unusable tool decision: {exc}") from exc
        except Exception as exc:
            raise RuntimeError(f"Gemini request failed: {exc}") from exc

        raw_tool = str(decision.get("tool", "")).strip().lower()
        normalized_tool = re.sub(r"[^a-z0-9]+", "_", raw_tool).strip("_")
        if "exposure" in normalized_tool:
            normalized_tool = "exposure_calculator"
        elif "sql" in normalized_tool or normalized_tool in {
            "database_query",
            "query_database",
            "text_to_query",
        }:
            normalized_tool = "sql_query"
        elif not normalized_tool and decision.get("sql"):
            normalized_tool = "sql_query"

        decision["tool"] = normalized_tool
        if normalized_tool not in {"sql_query", "exposure_calculator"}:
            raise RuntimeError("Gemini did not select a supported tool.")
        return decision

    def _answer_sql(self, sql: str) -> dict[str, Any]:
        result = sql_query(sql, self.db_path)
        if result["row_count"] == 1 and len(result["columns"]) == 1:
            value = result["rows"][0][result["columns"][0]]
            answer = f"The result is {value}."
        else:
            suffix = " (showing the first 200)" if result["truncated"] else ""
            answer = f"Found {result['row_count']} result row(s){suffix}."
        return {"answer": answer, "tool": "sql_query", "sql": sql, **result}

    def _answer_exposure(self, portfolio_name: str) -> dict[str, Any]:
        result = exposure_calculator(portfolio_name, self.db_path)
        summary = ", ".join(
            f"{item['sector']} {item['percentage']:.2f}%" for item in result["exposures"]
        )
        return {
            "answer": f"Equity sector exposure for {result['portfolio_name']}: {summary}.",
            "tool": "exposure_calculator",
            **result,
        }
