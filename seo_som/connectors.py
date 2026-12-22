"""Research sources and export destinations.

The sandbox only has SimulatedSource. To add a real one, write a class with the
same `fetch` method and return it from `source_for`.
"""

import hashlib
from dataclasses import dataclass
from typing import Protocol

from .models import Criterion as C
from .models import ObjectiveType as T
from .models import Signal
from .sample_data import Sample
from .scoring import clamp, score_growth, score_volume


@dataclass(frozen=True)
class ConnectorInfo:
    id: str
    name: str
    measures: str
    kind: str = "source"
    locked: bool = False
    default_enabled: bool = True


CONNECTORS = {
    c.id: c
    for c in [
        ConnectorInfo("keyword_volume", "Keyword volume", "Monthly searches"),
        ConnectorInfo("search_trends", "Search trends", "Yearly change in search interest"),
        ConnectorInfo("communities", "Online communities", "Discussions about the problem"),
        ConnectorInfo("marketplaces", "Marketplaces", "Product listings, reviews and prices"),
        ConnectorInfo("software_reviews", "Software reviews", "Rival tools and their complaints"),
        ConnectorInfo("competitor_pricing", "Competitor pricing", "Published prices and plans"),
        ConnectorInfo("job_postings", "Job postings", "Companies hiring to solve the problem"),
        ConnectorInfo("patents", "Patents and research", "New filings and publications"),
        ConnectorInfo("cost_model", "Cost estimate", "Built-in margin and effort estimate", locked=True),
        ConnectorInfo("google_sheets", "Google Sheets", "Exports the leaderboard to a spreadsheet", kind="destination", default_enabled=False),
    ]
}

# Which sources answer which question. This is what adapts to the objective.
_COSTS = {C.profitability: ["cost_model"], C.ease: ["cost_model"]}
PLANS: dict[T, dict[C, list[str]]] = {
    T.saas: {C.demand: ["keyword_volume", "communities"], C.growth: ["search_trends"], C.competition: ["software_reviews"], C.willingness_to_pay: ["competitor_pricing"], **_COSTS},
    T.health: {C.demand: ["keyword_volume", "communities"], C.growth: ["search_trends"], C.competition: ["marketplaces"], C.willingness_to_pay: ["marketplaces"], **_COSTS},
    T.household: {C.demand: ["keyword_volume", "marketplaces"], C.growth: ["search_trends"], C.competition: ["marketplaces"], C.willingness_to_pay: ["marketplaces"], **_COSTS},
    T.consumer: {C.demand: ["keyword_volume", "communities", "marketplaces"], C.growth: ["search_trends"], C.competition: ["marketplaces"], C.willingness_to_pay: ["marketplaces"], **_COSTS},
    T.b2b: {C.demand: ["job_postings", "communities"], C.growth: ["job_postings", "search_trends"], C.competition: ["software_reviews"], C.willingness_to_pay: ["competitor_pricing"], **_COSTS},
    T.emerging: {C.demand: ["keyword_volume", "communities"], C.growth: ["patents", "search_trends"], C.competition: ["patents"], C.willingness_to_pay: ["competitor_pricing"], **_COSTS},
}


class Source(Protocol):
    def fetch(self, sample: Sample, criterion: C) -> Signal: ...


class SimulatedSource:
    """Makes repeatable, invented readings from the sample data."""

    def __init__(self, info: ConnectorInfo):
        self.info = info

    def fetch(self, sample: Sample, criterion: C) -> Signal:
        digest = hashlib.sha256(f"{self.info.id}:{criterion}:{sample.id}".encode()).digest()
        spread = digest[0] / 255  # 0 to 1, always the same for the same input
        score, reading = self._reading(sample, criterion, spread)
        return Signal(source_id=self.info.id, source_name=self.info.name, criterion=criterion, reading=reading, score=score, simulated=True)

    def _reading(self, s: Sample, criterion: C, spread: float) -> tuple[float, str]:
        growth = s.growth + (spread - .5) * .2
        match self.info.id, criterion:
            case "keyword_volume", _:
                return score_volume(s.searches), f"{s.searches:,} searches a month"
            case "search_trends", _:
                return score_growth(s.growth), f"{s.growth:+.0%} in a year"
            case "communities", _:
                count = round(40 + spread * 460)
                return clamp(2 + spread * 3), f"{count} discussions a month"
            case "job_postings", C.demand:
                count = round(200 + spread * 2800)
                return clamp(2.5 + spread * 2.5), f"{count:,} related openings"
            case "job_postings", _:
                return score_growth(growth), f"{growth:+.0%} openings in a year"
            case "patents", C.growth:
                return score_growth(growth), f"{growth:+.0%} filings in a year"
            case "patents", _:
                return s.competition, f"{round(4 + (5 - s.competition) * 9)} active filers"
            case "marketplaces", C.demand:
                count = round(300 + spread * 5700)
                return clamp(2 + spread * 3), f"{count:,} reviews a month"
            case "marketplaces", C.competition:
                return s.competition, f"{round(20 + (5 - s.competition) * 110)} similar listings"
            case "software_reviews", _:
                return s.competition, f"{round(3 + (5 - s.competition) * 12)} rival tools"
            case "cost_model", C.profitability:
                return s.profitability, f"{round(15 + s.profitability * 13)}% gross margin"
            case "cost_model", _:
                return s.ease, f"{round(2 + (5 - s.ease) * 3)} months to launch"
            case _:  # willingness to pay, from prices
                return s.willingness_to_pay, f"${s.price * .8:,.0f} to ${s.price * 1.4:,.0f} typical price"


def source_for(source_id: str) -> Source:
    return SimulatedSource(CONNECTORS[source_id])
