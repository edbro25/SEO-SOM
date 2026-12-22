"""Turns the leaderboard into rows for CSV and Google Sheets."""

import csv
import io

from .models import OBJECTIVE_LABELS, Opportunity

HEADER = ["Rank", "Opportunity", "Category", "Score (1-5)", "Confidence", "Monthly searches", "Yearly growth", "SOM low (USD)", "SOM base (USD)", "SOM high (USD)", "Customers", "Next step", "Data"]


def safe(value):
    """Stop spreadsheets from running text as a formula."""
    return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def to_rows(items: list[Opportunity]) -> list[list]:
    rows = [HEADER]
    for o in items:
        row = [o.rank, o.name, OBJECTIVE_LABELS[o.objective], o.score, o.confidence, o.monthly_searches, o.yearly_growth, o.som.low, o.som.base, o.som.high, o.customers, o.next_step, "Simulated" if o.simulated else "Live"]
        rows.append([safe(value) for value in row])
    return rows


def to_csv(items: list[Opportunity]) -> str:
    out = io.StringIO()
    csv.writer(out).writerows(to_rows(items))
    return out.getvalue()
