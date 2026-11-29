import json

from types import SimpleNamespace

import pytest

from agent import sales_agent
from database import db
from utils import config


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "merchantwin-test.db"
    )
    db.init_db()
    db.import_merchants()


def _analysis_payload():

    return {
        "recommended_product": "Soundbox",
        "reasoning": "It addresses the merchant's missed payment alerts.",
        "next_action": "Offer Product Demo",
        "conversation_opening": "Would you like to see a demo?",
        "merchant_challenges": ["Missed payment notifications"],
        "sales_strategy": ["Demonstrate instant audio alerts"]
    }


def test_analysis_uses_gemini_response_and_persists_result(
    isolated_database,
    monkeypatch
):

    class FakeModels:

        def generate_content(self, **kwargs):
            assert kwargs["model"] == sales_agent.MODEL_NAME
            assert kwargs["config"].response_schema is sales_agent.LeadAnalysis
            return SimpleNamespace(
                parsed=None,
                text=json.dumps(_analysis_payload())
            )

    monkeypatch.setattr(
        sales_agent,
        "get_gemini_client",
        lambda: SimpleNamespace(models=FakeModels())
    )

    result = sales_agent.analyze_merchant("L001")

    assert result["success"]
    assert result["analysis"]["recommended_product"] == "Soundbox"
    assert result["analysis"]["reasoning"]
    assert result["analysis"]["next_action"] == "Offer Product Demo"
    assert db.get_ai_analysis("L001") == result

    merchant = db.get_merchant("L001")
    assert merchant["lead_score"] == result["score"]
    assert merchant["status"] == result["status"]


def test_invalid_gemini_response_is_reported_without_rule_only_success(
    isolated_database,
    monkeypatch
):

    class FakeModels:

        def generate_content(self, **kwargs):
            return SimpleNamespace(parsed=None, text="not valid JSON")

    monkeypatch.setattr(
        sales_agent,
        "get_gemini_client",
        lambda: SimpleNamespace(models=FakeModels())
    )

    result = sales_agent.analyze_merchant("L001")

    assert not result["success"]
    assert "invalid analysis" in result["error"].lower()
    assert db.get_ai_analysis("L001") is None
    assert db.get_merchant("L001")["lead_score"] is None


def test_missing_gemini_secret_returns_safe_configuration_error(
    isolated_database,
    monkeypatch
):

    monkeypatch.setattr(
        sales_agent,
        "get_config_value",
        lambda _name: None
    )

    result = sales_agent.analyze_merchant("L001")

    assert not result["success"]
    assert "GEMINI_API_KEY" in result["error"]
    assert db.get_ai_analysis("L001") is None


def test_gemini_exception_does_not_expose_exception_details(
    isolated_database,
    monkeypatch
):

    secret_marker = "never-show-this-credential"

    class FakeModels:

        def generate_content(self, **kwargs):
            raise RuntimeError(f"request failed with {secret_marker}")

    monkeypatch.setattr(
        sales_agent,
        "get_gemini_client",
        lambda: SimpleNamespace(models=FakeModels())
    )

    result = sales_agent.analyze_merchant("L001")

    assert not result["success"]
    assert secret_marker not in result["error"]
    assert db.get_ai_analysis("L001") is None


def test_parser_accepts_sdk_parsed_pydantic_response():

    expected = sales_agent.LeadAnalysis.model_validate(
        _analysis_payload()
    )
    response = SimpleNamespace(parsed=expected, text=None)

    assert sales_agent.parse_model_response(response) == expected


def test_config_reads_streamlit_secret_when_environment_is_unset(
    monkeypatch
):

    monkeypatch.delenv("TEST_RUNTIME_SECRET", raising=False)
    monkeypatch.setattr(
        config,
        "_read_streamlit_secret",
        lambda name: "  test-value  " if name == "TEST_RUNTIME_SECRET" else None
    )

    assert config.get_config_value("TEST_RUNTIME_SECRET") == "test-value"
