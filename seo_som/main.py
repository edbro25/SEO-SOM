"""The HTTP API. The dashboard in static/ uses these same endpoints."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.staticfiles import StaticFiles

from . import exports, research
from .connectors import CONNECTORS, ConnectorInfo
from .models import OBJECTIVE_LABELS, Connector, ConnectorUpdate, Dismissal, ObjectiveType, Opportunity, OpportunityList, Profile, ResearchPlan, SearchObjective, SheetsExport, SourceSummary, TrendPoint
from .sample_data import SAMPLES
from .store import Store

DEFAULT_SHEET = "SEO-SOM leaderboard"
api = APIRouter(prefix="/api/v1")
Objective = Annotated[SearchObjective, Query()]


def get_store(request: Request) -> Store:
    return request.app.state.store


State = Annotated[Store, Depends(get_store)]


def view(info: ConnectorInfo, saved: dict) -> Connector:
    return Connector(
        id=info.id, name=info.name, kind=info.kind, measures=info.measures, locked=info.locked,
        enabled=info.locked or saved.get("enabled", info.default_enabled),
        spreadsheet_name=saved.get("spreadsheet_name", DEFAULT_SHEET) if info.id == "google_sheets" else None,
    )


def connectors(store: Store) -> list[Connector]:
    saved = store.all("connector")
    return [view(info, saved.get(info.id, {})) for info in CONNECTORS.values()]


def enabled_ids(store: Store) -> set[str]:
    return {c.id for c in connectors(store) if c.enabled}


def leaderboard(objective: SearchObjective, store: Store) -> tuple[int, list[Opportunity]]:
    return research.rank(objective, enabled_ids(store), set(store.all("dismissal")))


def require_opportunity(opportunity_id: str):
    if opportunity_id not in research.BY_ID:
        raise HTTPException(404, "No opportunity has that ID.")
    return research.BY_ID[opportunity_id]


@api.get("/options", tags=["Research"])
def options() -> dict[str, list[dict[str, str]]]:
    """Values the search filters accept."""
    plain = lambda values: [{"value": v, "label": v} for v in dict.fromkeys(values)]
    return {
        "objective": [{"value": key, "label": label} for key, label in OBJECTIVE_LABELS.items()],
        "segment": plain(s.segment for s in SAMPLES),
        "geography": plain(g for s in SAMPLES for g in s.geographies),
        "business_model": plain(s.business_model for s in SAMPLES),
    }


@api.get("/research-plans/{objective}", tags=["Research"])
def research_plan(objective: ObjectiveType) -> ResearchPlan:
    """Which sources answer each question for this kind of objective."""
    return research.plan_for(objective)


@api.get("/opportunities", tags=["Research"])
def list_opportunities(objective: Objective, store: State) -> OpportunityList:
    """The ranked leaderboard, without dismissed opportunities."""
    total, items = leaderboard(objective, store)
    return OpportunityList(total=total, items=items)


@api.get("/opportunities/{opportunity_id}", tags=["Research"])
def get_opportunity(opportunity_id: str, store: State) -> Opportunity:
    return research.evaluate(require_opportunity(opportunity_id), enabled_ids(store))


@api.get("/trends", tags=["Research"])
def trends(objective: Objective, store: State) -> list[TrendPoint]:
    """Combined monthly search volume for the leaderboard."""
    _, items = leaderboard(objective, store)
    return [TrendPoint(month=points[0].month, volume=sum(p.volume for p in points)) for points in zip(*(i.trend for i in items))]


@api.get("/sources", tags=["Research"])
def sources(objective: Objective, store: State) -> list[SourceSummary]:
    """What each source contributed to the leaderboard."""
    _, items = leaderboard(objective, store)
    return research.summarize_sources(items, enabled_ids(store))


@api.get("/dismissals", tags=["Dismissals"])
def list_dismissals(store: State) -> list[Dismissal]:
    return [Dismissal(opportunity_id=i, name=research.BY_ID[i].name) for i in store.all("dismissal") if i in research.BY_ID]


@api.put("/dismissals/{opportunity_id}", tags=["Dismissals"])
def dismiss(opportunity_id: str, store: State) -> Dismissal:
    """Take an opportunity off the leaderboard."""
    sample = require_opportunity(opportunity_id)
    store.put("dismissal", opportunity_id, True)
    return Dismissal(opportunity_id=opportunity_id, name=sample.name)


@api.delete("/dismissals/{opportunity_id}", status_code=204, tags=["Dismissals"])
def restore(opportunity_id: str, store: State) -> None:
    """Put an opportunity back."""
    require_opportunity(opportunity_id)
    store.delete("dismissal", opportunity_id)


@api.get("/profile", tags=["Settings"])
def get_profile(store: State) -> Profile:
    return Profile(**store.all("settings").get("profile", {}))


@api.put("/profile", tags=["Settings"])
def save_profile(profile: Profile, store: State) -> Profile:
    store.put("settings", "profile", profile.model_dump())
    return profile


@api.get("/connectors", tags=["Settings"])
def list_connectors(store: State) -> list[Connector]:
    return connectors(store)


@api.patch("/connectors/{connector_id}", tags=["Settings"])
def update_connector(connector_id: str, update: ConnectorUpdate, store: State) -> Connector:
    """Turn a connector on or off. The sandbox never asks for credentials."""
    info = CONNECTORS.get(connector_id)
    if not info:
        raise HTTPException(404, "No connector has that ID.")
    changes = update.model_dump(exclude_none=True)
    if info.locked and changes.get("enabled") is False:
        raise HTTPException(409, f"{info.name} is built in and always on.")
    if "spreadsheet_name" in changes and connector_id != "google_sheets":
        raise HTTPException(422, "Only Google Sheets has a spreadsheet name.")
    saved = {**store.all("connector").get(connector_id, {}), **changes}
    store.put("connector", connector_id, saved)
    return view(info, saved)


@api.get("/exports/opportunities.csv", tags=["Exports"], response_class=Response)
def export_csv(objective: Objective, store: State) -> Response:
    """Download the leaderboard. Google Sheets can import this file."""
    _, items = leaderboard(objective, store)
    return Response(exports.to_csv(items), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="seo-som-leaderboard.csv"'})


@api.post("/exports/google-sheets", tags=["Exports"])
def export_sheets(objective: Objective, store: State) -> SheetsExport:
    """Simulated: returns the rows that would be written and sends nothing."""
    sheet = next(c for c in connectors(store) if c.id == "google_sheets")
    if not sheet.enabled:
        raise HTTPException(409, "Turn on Google Sheets in Settings first.")
    _, items = leaderboard(objective, store)
    return SheetsExport(
        spreadsheet_name=sheet.spreadsheet_name, row_count=len(items), rows=exports.to_rows(items),
        message=f"Simulated export: {len(items)} rows for “{sheet.spreadsheet_name}”. Nothing was sent to Google.",
    )


def create_app(store: Store | None = None) -> FastAPI:
    app = FastAPI(title="SEO-SOM sandbox API", version="0.1.0", description="Every figure in this sandbox is simulated.")
    app.state.store = store or Store()
    app.include_router(api)
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="dashboard")
    return app
