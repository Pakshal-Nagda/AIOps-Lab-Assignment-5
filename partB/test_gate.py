from eta_mlflow import decide

def test_decide_all_pass():
    prod = {"mae": 10.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 8.0}
    cand = {"mae": 9.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 9.0}
    assert decide(prod, cand)["promote"] is True

def test_decide_fails_gain():
    prod = {"mae": 10.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 8.0}
    cand = {"mae": 9.8, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 9.0}
    assert decide(prod, cand)["promote"] is False

def test_decide_fails_latency():
    prod = {"mae": 10.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 8.0}
    cand = {"mae": 9.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 11.0}
    assert decide(prod, cand)["promote"] is False

def test_decide_fails_slice_rush():
    prod = {"mae": 10.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 8.0}
    cand = {"mae": 9.0, "mae_rush": 12.1, "mae_rain": 11.0, "p95_ms": 9.0}
    assert decide(prod, cand)["promote"] is False

def test_decide_boundary_slice_rain():
    prod = {"mae": 10.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 8.0}
    cand = {"mae": 9.0, "mae_rush": 12.0, "mae_rain": 11.049    , "p95_ms": 9.0}
    assert decide(prod, cand)["promote"] is True
    
def test_decide_boundary_latency():
    prod = {"mae": 10.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 8.0}
    cand = {"mae": 9.0, "mae_rush": 12.0, "mae_rain": 11.0, "p95_ms": 10.0}
    assert decide(prod, cand)["promote"] is True
