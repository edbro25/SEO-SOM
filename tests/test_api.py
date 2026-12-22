import csv
import io

import pytest
from fastapi.testclient import TestClient

from seo_som.exports import safe
from seo_som.main import create_app
from seo_som.models import ObjectiveType
from seo_som.store import Store

API = "/api/v1"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Store(tmp_path / "test.db")))


def top(client, **params):
    response = client.get(f"{API}/opportunities", params=params)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def test_leaderboard_is_ranked_top_ten(client):
    items = top(client)
    assert [i["rank"] for i in items] == list(range(1, 11))
    assert [i["score"] for i in items] == sorted((i["score"] for i in items), reverse=True)
    assert all(i["simulated"] and i["confidence"] == 1 for i in items)


@pytest.mark.parametrize("objective", list(ObjectiveType))
def test_every_objective_fills_the_leaderboard(client, objective):
    assert len(top(client, objective=objective)) == 10


def test_dismissing_promotes_the_next_and_restoring_undoes_it(client):
    before = [i["id"] for i in top(client, limit=11)]
    assert client.put(f"{API}/dismissals/{before[0]}").status_code == 200
    assert [i["id"] for i in top(client)] == before[1:]
    assert client.get(f"{API}/dismissals").json()[0]["opportunity_id"] == before[0]
    assert client.delete(f"{API}/dismissals/{before[0]}").status_code == 204
    assert [i["id"] for i in top(client)] == before[:10]


def test_filters(client):
    assert all(i["price"] <= 40 for i in top(client, max_price=40))
    assert all("Europe" in i["geographies"] for i in top(client, geography="Europe"))
    assert [i["name"] for i in top(client, q="food trucks")] == ["Compliance tracker for food trucks"]
    assert client.get(f"{API}/opportunities", params={"objective": "nope"}).status_code == 422


def test_plans_differ_by_objective(client):
    plans = [client.get(f"{API}/research-plans/{o}").json()["steps"] for o in ("saas", "household", "b2b")]
    assert plans[0] != plans[1] != plans[2]


def test_turning_off_a_source_lowers_confidence(client):
    client.patch(f"{API}/connectors/search_trends", json={"enabled": False})
    item = top(client, objective="household", q="pantry")[0]
    assert item["criteria"]["growth"] is None
    assert item["confidence"] == pytest.approx(5 / 6, abs=.01)
    assert client.patch(f"{API}/connectors/cost_model", json={"enabled": False}).status_code == 409


def test_trends_match_the_leaderboard(client):
    points = client.get(f"{API}/trends").json()
    assert len(points) == 24
    assert points[-1]["volume"] == sum(i["monthly_searches"] for i in top(client))
    assert client.get(f"{API}/trends", params={"q": "zzzz"}).json() == []


def test_profile_is_saved_and_checked(client):
    profile = {"name": "Test User", "email": "test@example.com", "company": "Example", "role": "Analyst"}
    assert client.put(f"{API}/profile", json=profile).status_code == 200
    assert client.get(f"{API}/profile").json() == profile
    assert client.put(f"{API}/profile", json={**profile, "email": "nope"}).status_code == 422


def test_exports(client):
    assert client.post(f"{API}/exports/google-sheets").status_code == 409
    client.patch(f"{API}/connectors/google_sheets", json={"enabled": True, "spreadsheet_name": "Ideas"})
    export = client.post(f"{API}/exports/google-sheets").json()
    assert (export["simulated"], export["spreadsheet_name"], export["row_count"]) == (True, "Ideas", 10)
    rows = list(csv.reader(io.StringIO(client.get(f"{API}/exports/opportunities.csv").text)))
    assert len(rows) == 11 and rows[1][-1] == "Simulated"
    assert safe("=1+1") == "'=1+1"
