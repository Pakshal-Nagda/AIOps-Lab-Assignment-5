import pytest
from fastapi.testclient import TestClient
from eta_app import app

client = TestClient(app)

def test_valid_request():
    res = client.post("/v1/models/eta:predict", json={"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.status_code == 200
    assert "predictions" in res.json()
    assert "request_id" in res.json()

def test_batch_order():
    instances = [
        {"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5},
        {"distance_km": 20, "n_stops": 4, "hour": 12, "weekday": 2, "traffic_index": 0.8, "rain": 1, "weight_kg": 10},
        {"distance_km": 30, "n_stops": 8, "hour": 14, "weekday": 3, "traffic_index": 0.8, "rain": 1, "weight_kg": 50}
    ]
    res1 = client.post("/v1/models/eta:predict", json={"instances": instances})
    res2 = client.post("/v1/models/eta:predict", json={"instances": instances[::-1]})
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert len(res1.json()["predictions"]) == len(res2.json()["predictions"]) == 3
    assert res1.json()["predictions"] == res2.json()["predictions"][::-1]

def test_invalid_input_type():
    res = client.post("/v1/models/eta:predict", json={"instances": [{"distance_km": "invalid", "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.status_code == 422

def test_invalid_input_range():
    res = client.post("/v1/models/eta:predict", json={"instances": [{"distance_km": 600, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.status_code == 422

def test_missing_field():
    res = client.post("/v1/models/eta:predict", json={"instances": [{"n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.status_code == 422

def test_cross_field_rule():
    res = client.post("/v1/models/eta:predict", json={"instances": [{"distance_km": 160, "n_stops": 25, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.status_code == 422
    assert "infeasible" in res.text

def test_batch_size_limit():
    res = client.post("/v1/models/eta:predict", json={"instances": []})
    assert res.status_code == 422
    res = client.post("/v1/models/eta:predict", json={"instances": [{"distance_km": 160, "n_stops": 25, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}] * 501})
    assert res.status_code == 422

def test_request_id_echo():
    res = client.post("/v1/models/eta:predict", headers={"X-Request-ID": "my-test-id"}, json={"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.headers["x-request-id"] == "my-test-id"
    assert res.json()["request_id"] == "my-test-id"

def test_request_id_generation():
    res = client.post("/v1/models/eta:predict", headers={}, json={"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.headers["x-request-id"] == res.json()["request_id"] != ""

def test_metrics_output():
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "eta_requests_total" in res.text

def test_generic_500(monkeypatch):
    from eta_app import model
    def mock_predict(*args, **kwargs):
        raise ValueError("Simulated crash")
    monkeypatch.setattr(model, "predict", mock_predict)
    res = client.post("/v1/models/eta:predict", json={"instances": [{"distance_km": 10, "n_stops": 2, "hour": 10, "weekday": 1, "traffic_index": 0.5, "rain": 0, "weight_kg": 5}]})
    assert res.status_code == 500
