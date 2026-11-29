from pathlib import Path

import requests
from streamlit.testing.v1 import AppTest

from database import db
from utils import backend


def test_all_streamlit_pages_render_without_exceptions(
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "streamlit" / "merchantwin.db"
    )
    db.initialize_database()

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path)).run()
    assert not app.exception
    assert "Submit Enquiry" in [button.label for button in app.button]

    page_names = [
        "Overview",
        "Merchant CRM",
        "AI Intelligence",
        "Voice Agent",
        "Meetings",
        "Follow-ups",
        "Activity Logs",
        "Human Escalations"
    ]

    app.sidebar.radio[0].set_value("Sales Portal").run()
    assert not app.exception

    for page_name in page_names:
        app.sidebar.radio[1].set_value(page_name).run()
        assert not app.exception, f"{page_name} raised a Streamlit exception"


def test_missing_cloud_backend_configuration_is_shown_without_crash(
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "cloud" / "merchantwin.db"
    )
    monkeypatch.setenv("APP_ENV", "cloud")
    monkeypatch.delenv("BACKEND_API_URL", raising=False)
    monkeypatch.delenv("BACKEND_API_KEY", raising=False)

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path)).run()

    assert not app.exception
    assert len(app.error) > 0


def test_unavailable_shared_backend_does_not_crash_workspace(
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "unavailable" / "merchantwin.db"
    )
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv(
        "BACKEND_API_URL",
        "http://127.0.0.1:8000"
    )
    monkeypatch.setenv("BACKEND_API_KEY", "test-backend-key")

    def unavailable_request(*_args, **_kwargs):
        raise requests.ConnectionError("private test detail")

    monkeypatch.setattr(backend.requests, "request", unavailable_request)

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path)).run()
    app.sidebar.radio[0].set_value("Sales Portal").run()

    assert not app.exception
    assert len(app.error) > 0
