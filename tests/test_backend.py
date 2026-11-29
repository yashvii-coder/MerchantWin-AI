import pytest
import requests

from utils import backend


def test_local_mode_uses_local_database_without_api_url(monkeypatch):
    values = {
        "APP_ENV": "local",
        "BACKEND_API_URL": None,
        "BACKEND_API_KEY": "local-api-key"
    }
    monkeypatch.setattr(
        backend,
        "get_config_value",
        lambda name: values.get(name)
    )

    assert backend.create_backend_client() is None


def test_cloud_mode_requires_shared_backend_credentials(monkeypatch):
    monkeypatch.setattr(
        backend,
        "get_config_value",
        lambda name: "cloud" if name == "APP_ENV" else None
    )

    with pytest.raises(
        backend.BackendConfigurationError,
        match="BACKEND_API_URL and BACKEND_API_KEY"
    ):
        backend.create_backend_client()


def test_cloud_mode_rejects_loopback_backend_url(monkeypatch):
    values = {
        "APP_ENV": "cloud",
        "BACKEND_API_URL": "http://127.0.0.1:8000",
        "BACKEND_API_KEY": "test-key"
    }
    monkeypatch.setattr(
        backend,
        "get_config_value",
        lambda name: values.get(name)
    )

    with pytest.raises(
        backend.BackendConfigurationError,
        match="public HTTPS"
    ):
        backend.create_backend_client()


def test_backend_url_requires_api_key(monkeypatch):
    values = {
        "APP_ENV": "local",
        "BACKEND_API_URL": "http://127.0.0.1:8000",
        "BACKEND_API_KEY": None
    }
    monkeypatch.setattr(
        backend,
        "get_config_value",
        lambda name: values.get(name)
    )

    with pytest.raises(
        backend.BackendConfigurationError,
        match="BACKEND_API_KEY is required"
    ):
        backend.create_backend_client()


def test_invalid_backend_url_is_reported_as_configuration_error(monkeypatch):
    values = {
        "APP_ENV": "cloud",
        "BACKEND_API_URL": "https://[invalid",
        "BACKEND_API_KEY": "test-key"
    }
    monkeypatch.setattr(
        backend,
        "get_config_value",
        lambda name: values.get(name)
    )

    with pytest.raises(
        backend.BackendConfigurationError,
        match="valid HTTP\\(S\\) URL"
    ):
        backend.create_backend_client()


def test_unavailable_backend_error_does_not_expose_request_details(
    monkeypatch
):
    secret_marker = "private-key-marker"

    def fail_request(*_args, **_kwargs):
        raise requests.ConnectionError(secret_marker)

    monkeypatch.setattr(backend.requests, "request", fail_request)
    client = backend.BackendClient(
        "https://merchantwin-api.example",
        secret_marker
    )

    with pytest.raises(backend.BackendUnavailableError) as error:
        client.get("/health")

    assert secret_marker not in str(error.value)
