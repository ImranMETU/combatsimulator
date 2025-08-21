from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json().get("ok") is True

def test_simulate_basic():
    payload = {
        "attacker": {"__root__": {"Heavy Infantry": 10, "Cavalry": 5, "Light Infantry": 10, "Siege": 2}},
        "defender": {"__root__": {"Heavy Infantry": 8, "Cavalry": 3, "Light Infantry": 8, "Siege": 0}},
        "city": {"wall_level": 2, "building_hp": 100}
    }
    r = client.post("/simulate", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert "log" in data and isinstance(data["log"], list)
    assert "attacker_survivors" in data and "defender_survivors" in data
    # invariants: survivors never exceed inputs
    for k, v in data["attacker_survivors"].items():
        assert v <= payload["attacker"]["__root__"].get(k, 0)
    for k, v in data["defender_survivors"].items():
        assert v <= payload["defender"]["__root__"].get(k, 0)

def test_siege_requires_frontline():
    payload = {
        "attacker": {"__root__": {"Heavy Infantry": 0, "Cavalry": 0, "Light Infantry": 20, "Siege": 5}},
        "defender": {"__root__": {"Heavy Infantry": 10, "Cavalry": 0, "Light Infantry": 0, "Siege": 0}},
        "city": {"wall_level": 0, "building_hp": 100}
    }
    r = client.post("/simulate", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["phases"]["siege"]["siege_damage"] == 0

def test_validation_rejects_negative():
    payload = {
        "attacker": {"__root__": {"Heavy Infantry": -1}},  # invalid
        "defender": {"__root__": {}},
        "city": {"wall_level": 0, "building_hp": 100}
    }
    r = client.post("/simulate", json=payload)
    assert r.status_code in (400, 422)
