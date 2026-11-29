import importlib

from fastapi.testclient import TestClient

from database import db


def test_authenticated_api_routes_use_one_database(
    tmp_path,
    monkeypatch
):
    monkeypatch.setenv("BACKEND_API_KEY", "test-backend-key")
    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "api" / "merchantwin.db"
    )

    import api

    api = importlib.reload(api)
    client = TestClient(api.app)
    headers = {"X-API-Key": "test-backend-key"}

    tool_paths = {
        route.path
        for route in api.app.routes
        if route.path.startswith("/tools/")
    }
    assert tool_paths == {
        "/tools/get-merchant",
        "/tools/analyze-lead",
        "/tools/get-available-slots",
        "/tools/book-meeting",
        "/tools/verify-booking",
        "/tools/schedule-followup",
        "/tools/escalate-to-human",
        "/tools/mark-do-not-contact",
        "/tools/save-conversation"
    }

    assert client.get("/merchants").status_code == 401
    assert client.get("/merchants", headers=headers).status_code == 200
    assert client.get("/dashboard/stats", headers=headers).status_code == 200
    assert client.get("/activity-logs", headers=headers).status_code == 200
    assert client.get("/meetings", headers=headers).status_code == 200
    assert client.get("/demo-slots", headers=headers).status_code == 200
    assert client.get("/follow-ups", headers=headers).status_code == 200
    assert client.get("/escalations", headers=headers).status_code == 200

    payload = {
        "owner_name": "Test Owner",
        "business_name": "Test Merchant",
        "business_type": "Retail Store",
        "city": "Test City",
        "monthly_revenue": 100000,
        "daily_transactions": 50,
        "payment_method": "UPI",
        "interested_product": "Soundbox",
        "interest_level": "High",
        "preferred_language": "English",
        "pain_point": "Missed payment notifications",
        "consent": True
    }
    created = client.post(
        "/merchants",
        json=payload,
        headers=headers
    )
    assert created.status_code == 200
    lead_id = created.json()

    merchant = client.get(
        f"/merchants/{lead_id}",
        headers=headers
    )
    assert merchant.status_code == 200
    assert merchant.json()["business_name"] == "Test Merchant"

    analysis = client.get(
        f"/ai-analyses/{lead_id}",
        headers=headers
    )
    assert analysis.status_code == 200
    assert analysis.json() is None
