"""Tests for /api/questions."""
import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path))


def body(client, name, **extra):
    config = client.get(f"/api/automata/{name}").json()
    return {"automaton": config["automaton"], "initial_state": config["initial_state"], **extra}


def horizontal():
    return [["DEAD"] * 5, ["DEAD"] * 5, ["DEAD", "ALIVE", "ALIVE", "ALIVE", "DEAD"], ["DEAD"] * 5, ["DEAD"] * 5]


def test_question_catalogue(client):
    data = client.get("/api/questions").json()
    assert [q["id"] for q in data["questions"]] == ["q1", "q2", "q3", "q4", "q5"]
    assert data["statuses"] == ["FOUND", "PROVEN_NO", "UNKNOWN"]


def test_common_analysis_contract(client):
    data = client.post("/api/questions/analyze", json=body(client, "game_of_life", max_steps=20)).json()
    for key in ("status", "generation", "cycle_start", "cycle_length", "steps_computed", "max_steps", "limit_reached"):
        assert key in data
    assert (data["status"], data["cycle_start"], data["cycle_length"]) == ("FOUND", 0, 2)
    target = client.post("/api/questions/analyze",
                         json=body(client, "game_of_life", max_steps=20, target=horizontal())).json()
    assert (target["subject"], target["status"], target["generation"]) == ("target", "FOUND", 1)


def test_all_five_questions(client):
    q1 = client.post("/api/questions/q1", json=body(client, "game_of_life", generations=999)).json()
    assert q1["status"] == "FOUND" and q1["details"]["grid"] == horizontal() and q1["details"]["via_cycle"]
    q2 = client.post("/api/questions/q2", json=body(client, "crystal_growth")).json()
    assert (q2["status"], q2["generation"]) == ("FOUND", 2)
    assert client.post("/api/questions/q2", json=body(client, "game_of_life")).json()["status"] == "PROVEN_NO"
    q3 = client.post("/api/questions/q3", json=body(client, "game_of_life", target=horizontal())).json()
    assert (q3["status"], q3["generation"]) == ("FOUND", 1)
    q4 = client.post("/api/questions/q4", json=body(client, "crystal_growth", generations=1, state="CRYSTAL")).json()
    assert q4["details"]["count"] == 9
    q5 = client.post("/api/questions/q5", json=body(client, "brians_brain")).json()
    assert q5["status"] == "FOUND" and q5["details"]["fixed_point"] is True


def test_limit_is_unknown(client):
    data = client.post("/api/questions/q5", json=body(client, "game_of_life", max_steps=1)).json()
    assert (data["status"], data["limit_reached"]) == ("UNKNOWN", True)


@pytest.mark.parametrize("path,extra", [
    ("q5", {"max_steps": -1}),
    ("q5", {"max_steps": 5001}),
    ("q5", {"max_steps": True}),
    ("q1", {}),                                   # missing generations
    ("q3", {}),                                   # missing target
    ("q4", {"generations": 1, "state": "ZOMBIE"}),
    ("q3", {"target": [["DEAD"] * 5]}),           # target has the wrong height
    ("q5", {"unexpected": 1}),
])
def test_invalid_requests_return_422(client, path, extra):
    response = client.post(f"/api/questions/{path}", json=body(client, "game_of_life", **extra))
    assert response.status_code == 422
    assert "error" in response.json()


def test_invalid_initial_state(client):
    request = body(client, "game_of_life")
    request["initial_state"][0][0] = "ZOMBIE"
    response = client.post("/api/questions/q2", json=request)
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"].startswith("initial_state")
