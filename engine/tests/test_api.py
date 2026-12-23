from fastapi.testclient import TestClient
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..")); from api.main import app

c = TestClient(app)


def test_agent_game_flow():
    g = c.post("/game/new", json={"mode": "agent", "agent": "chaban"}).json()
    r = c.post(f"/game/{g['id']}/move", json={"hole": g["legal"][0]}).json()
    assert r["reply"] is not None and r["quality"] in ("best", "good", "mistake", "blunder")
    h = c.get(f"/game/{g['id']}/hint?lang=ru&depth=2").json()
    assert h["text"] and h["dropped"] == []


def test_arena_and_friend():
    g = c.post("/game/new", json={"mode": "arena", "agent_a": "bala", "agent_b": "chaban"}).json()
    for _ in range(4):
        g = c.post(f"/game/{g['id']}/step").json()
    assert len(g["history"]) == 4
    f = c.post("/game/new", json={"mode": "friend"}).json()
    r = c.post(f"/game/{f['id']}/move", json={"hole": 3}).json()
    assert r["reply"] is None and r["state"]["to_move"] == 1


def test_misc_endpoints():
    assert len(c.get("/agents").json()) == 7
    assert "level" in c.get("/difficulty/next?level=4&form=-1").json()
    assert len(c.post("/class/schedule", json=["a", "b", "c", "d"]).json()) == 3
