import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from fastapi.testclient import TestClient
from main import app
from config import MAX_BITS

client = TestClient(app)


def fetch_bits(groups):
    """Submit a request, then poll until the job is done."""
    submitted = client.post("/quantum/bits", json={"groups": groups})
    assert submitted.status_code == 202
    return client.get(f"/quantum/bits/{submitted.json()['job_id']}")


def test_valid_request_returns_bits():
    response = fetch_bits({"a": 3, "b": 5})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "done"
    assert set(data["bits"].keys()) == {"a", "b"}
    assert len(data["bits"]["a"]) == 3
    assert len(data["bits"]["b"]) == 5
    assert "backend" in data


def test_empty_attribute_name_rejected():
    response = client.post("/quantum/bits", json={"groups": {"": 3}})
    assert response.status_code == 422


def test_over_cap_rejected():
    response = client.post("/quantum/bits", json={"groups": {"a": MAX_BITS + 1}})
    assert response.status_code == 422


def test_total_over_cap_rejected():
    # Each group is under the cap on its own, but the sum is not
    half = MAX_BITS // 2 + 1
    response = client.post("/quantum/bits", json={"groups": {"a": half, "b": half}})
    assert response.status_code == 422


def test_total_at_cap_accepted():
    half = MAX_BITS // 2
    rest = MAX_BITS - half
    response = fetch_bits({"a": half, "b": rest})
    assert response.status_code == 200


def test_negative_count_rejected():
    response = client.post("/quantum/bits", json={"groups": {"a": -3}})
    assert response.status_code == 422


def test_unknown_job_id_returns_404():
    assert client.get("/quantum/bits/nope").status_code == 404


def test_result_is_delivered_once():
    submitted = client.post("/quantum/bits", json={"groups": {"a": 3}}).json()
    url = f"/quantum/bits/{submitted['job_id']}"
    assert client.get(url).json()["status"] == "done"
    assert client.get(url).status_code == 404


def test_queued_job_reports_pending_then_done(monkeypatch):
    import main

    ready = []
    monkeypatch.setattr(main.active_provider, "submit", lambda g: g)
    monkeypatch.setattr(
        main.active_provider, "poll", lambda g: {"a": "01"} if ready else None
    )
    submitted = client.post("/quantum/bits", json={"groups": {"a": 2}}).json()
    url = f"/quantum/bits/{submitted['job_id']}"
    assert client.get(url).json()["status"] == "pending"
    ready.append(True)
    assert client.get(url).json() == {
        "status": "done",
        "bits": {"a": "01"},
        "backend": main.active_provider.name,
    }


def test_failed_job_returns_502(monkeypatch):
    import main

    def boom(handle):
        raise RuntimeError("cancelled")

    monkeypatch.setattr(main.active_provider, "poll", boom)
    submitted = client.post("/quantum/bits", json={"groups": {"a": 2}}).json()
    assert client.get(f"/quantum/bits/{submitted['job_id']}").status_code == 502


def test_providers_are_not_created_until_selected():
    """Only the BACKEND provider is created, so non-IBM backends never
    need IBM credentials (see architecture.md)."""
    import main

    assert all(isinstance(cls, type) for cls in main.providers.values())
    assert not isinstance(main.active_provider, main.IBMProvider)
