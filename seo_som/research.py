"""Filters, scores and ranks opportunities for a search objective."""

from math import sin

from .connectors import CONNECTORS, PLANS, source_for
from .models import OBJECTIVE_LABELS, ObjectiveType, Opportunity, PlanStep, ResearchPlan, SearchObjective, SomEstimate, SourceSummary, TrendPoint
from .sample_data import SAMPLES, Sample
from .scoring import overall, score_criteria

LAST_MONTH = (2026, 11)
BY_ID = {s.id: s for s in SAMPLES}


def trend(sample: Sample, months: int = 24) -> list[TrendPoint]:
    """Invented monthly volumes that end at the sample's current volume."""
    phase = sum(map(ord, sample.id)) % 12
    wobble = lambda i: 1 + .05 * sin((i + phase) * .9)
    points = []
    for i in range(months):
        ago = months - 1 - i
        index = LAST_MONTH[0] * 12 + LAST_MONTH[1] - 1 - ago
        volume = sample.searches * (1 + sample.growth) ** (-ago / 12) * wobble(i) / wobble(months - 1)
        points.append(TrendPoint(month=f"{index // 12}-{index % 12 + 1:02d}", volume=round(volume)))
    return points


def plan_for(objective: ObjectiveType) -> ResearchPlan:
    steps = [PlanStep(criterion=c, sources=[CONNECTORS[i].name for i in ids]) for c, ids in PLANS[objective].items()]
    return ResearchPlan(objective=objective, label=OBJECTIVE_LABELS[objective], steps=steps)


def estimate_som(s: Sample) -> SomEstimate:
    revenue = s.price * (12 if s.business_model == "Subscription" else 1)
    base = s.reachable * s.share * revenue
    return SomEstimate(low=round(base * .5), base=round(base), high=round(base * 2), reachable_customers=s.reachable, base_share=s.share, annual_revenue_per_customer=revenue)


def evaluate(s: Sample, enabled: set[str]) -> Opportunity:
    signals = [source_for(source).fetch(s, criterion) for criterion, sources in PLANS[s.objective].items() for source in sources if source in enabled]
    criteria = score_criteria(signals)
    score, confidence = overall(criteria)
    return Opportunity(
        id=s.id, name=s.name, objective=s.objective, problem=s.problem, customers=s.customers, segment=s.segment,
        business_model=s.business_model, price=s.price, geographies=list(s.geographies), monthly_searches=s.searches,
        yearly_growth=s.growth, score=score, confidence=confidence, criteria=criteria, som=estimate_som(s), trend=trend(s),
        signals=signals, competitors=list(s.competitors), startup_cost_low=s.cost[0], startup_cost_high=s.cost[1],
        monetization=f"{s.business_model}, about ${s.price:,.0f} {'a month' if s.business_model == 'Subscription' else 'per sale'}",
        next_step=s.next_step,
    )


def matches(s: Sample, o: SearchObjective) -> bool:
    text = " ".join([s.name, s.problem, s.customers, OBJECTIVE_LABELS[s.objective]]).lower()
    return (
        (not o.q or all(word in text for word in o.q.lower().split()))
        and (not o.objective or o.objective == s.objective or o.objective in s.also)
        and (not o.segment or o.segment == s.segment)
        and (not o.geography or o.geography in s.geographies)
        and (not o.business_model or o.business_model == s.business_model)
        and (o.min_price is None or s.price >= o.min_price)
        and (o.max_price is None or s.price <= o.max_price)
    )


def rank(objective: SearchObjective, enabled: set[str], dismissed: set[str]) -> tuple[int, list[Opportunity]]:
    found = [evaluate(s, enabled) for s in SAMPLES if s.id not in dismissed and matches(s, objective)]
    found.sort(key=lambda o: (-o.score, -o.som.base, o.name))
    top = found[: objective.limit]
    for position, item in enumerate(top, 1):
        item.rank = position
    return len(found), top


def summarize_sources(items: list[Opportunity], enabled: set[str]) -> list[SourceSummary]:
    result = []
    for info in CONNECTORS.values():
        if info.kind != "source":
            continue
        scores = [s.score for item in items for s in item.signals if s.source_id == info.id]
        result.append(SourceSummary(id=info.id, name=info.name, measures=info.measures, enabled=info.id in enabled, signal_count=len(scores), average_score=round(sum(scores) / len(scores), 2) if scores else None))
    return result
