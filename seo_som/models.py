"""Request and response shapes. These define the public API."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ObjectiveType(StrEnum):
    saas = "saas"
    health = "health"
    household = "household"
    consumer = "consumer"
    b2b = "b2b"
    emerging = "emerging"


OBJECTIVE_LABELS = {
    ObjectiveType.saas: "AI software and SaaS",
    ObjectiveType.health: "Health and wellness",
    ObjectiveType.household: "Household products",
    ObjectiveType.consumer: "Consumer products",
    ObjectiveType.b2b: "Underserved B2B",
    ObjectiveType.emerging: "Emerging technology",
}


class Criterion(StrEnum):
    demand = "demand"
    growth = "growth"
    competition = "competition"
    willingness_to_pay = "willingness_to_pay"
    profitability = "profitability"
    ease = "ease"


class SearchObjective(BaseModel):
    """What to research. Every field is optional."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = Field(None, max_length=100, description="Market, industry or product keywords")
    objective: ObjectiveType | None = None
    segment: str | None = Field(None, max_length=50, description="Customer segment")
    geography: str | None = Field(None, max_length=50)
    business_model: str | None = Field(None, max_length=50)
    min_price: float | None = Field(None, ge=0)
    max_price: float | None = Field(None, ge=0)
    limit: int = Field(10, ge=1, le=50)


class Signal(BaseModel):
    source_id: str
    source_name: str
    criterion: Criterion
    reading: str
    score: float = Field(ge=1, le=5)
    simulated: bool


class TrendPoint(BaseModel):
    month: str
    volume: int


class SomEstimate(BaseModel):
    """reachable customers x share won x annual revenue per customer"""

    low: int
    base: int
    high: int
    reachable_customers: int
    base_share: float
    annual_revenue_per_customer: float


class Opportunity(BaseModel):
    id: str
    rank: int | None = None
    name: str
    objective: ObjectiveType
    problem: str
    customers: str
    segment: str
    business_model: str
    price: float
    geographies: list[str]
    monthly_searches: int
    yearly_growth: float
    score: float
    confidence: float = Field(description="Share of the six criteria that have evidence, 0 to 1")
    criteria: dict[Criterion, float | None]
    som: SomEstimate
    trend: list[TrendPoint]
    signals: list[Signal]
    competitors: list[str]
    monetization: str
    startup_cost_low: int
    startup_cost_high: int
    next_step: str
    simulated: bool = True


class OpportunityList(BaseModel):
    total: int = Field(description="Matches before the limit, excluding dismissed ones")
    items: list[Opportunity]


class PlanStep(BaseModel):
    criterion: Criterion
    sources: list[str]


class ResearchPlan(BaseModel):
    objective: ObjectiveType
    label: str
    steps: list[PlanStep]


class SourceSummary(BaseModel):
    id: str
    name: str
    measures: str
    enabled: bool
    signal_count: int
    average_score: float | None


class Dismissal(BaseModel):
    opportunity_id: str
    name: str


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field("Sandbox user", min_length=1, max_length=100)
    email: str = Field("", max_length=200, pattern=r"^$|^[^@\s]+@[^@\s]+\.[^@\s]+$")
    company: str = Field("", max_length=100)
    role: str = Field("", max_length=100)


class Connector(BaseModel):
    id: str
    name: str
    kind: str = Field(description="'source' or 'destination'")
    measures: str
    enabled: bool
    locked: bool
    simulated: bool = True
    spreadsheet_name: str | None = None


class ConnectorUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    enabled: bool | None = None
    spreadsheet_name: str | None = Field(None, min_length=1, max_length=100)


class SheetsExport(BaseModel):
    simulated: bool = True
    spreadsheet_name: str
    row_count: int
    rows: list[list[str | int | float]]
    message: str
