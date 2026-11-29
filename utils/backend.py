from urllib.parse import urlsplit

import requests

from utils.config import get_config_value


class BackendError(RuntimeError):
    pass


class BackendConfigurationError(BackendError):
    pass


class BackendUnavailableError(BackendError):
    pass


class BackendClient:

    def __init__(self, base_url, api_key, timeout=8):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def get(self, path):
        return self._request("GET", path)

    def post(self, path, payload):
        return self._request("POST", path, payload)

    def _request(self, method, path, payload=None):
        try:
            response = requests.request(
                method,
                self.base_url + path,
                json=payload,
                headers={"X-API-Key": self.api_key},
                timeout=self.timeout
            )
        except requests.RequestException as error:
            raise BackendUnavailableError(
                "The shared data service is unavailable. Check its public "
                "URL and health, then retry."
            ) from error

        if response.status_code in (401, 403):
            raise BackendConfigurationError(
                "The shared data service rejected authentication. Verify "
                "BACKEND_API_KEY in Streamlit Secrets and the API service."
            )

        if response.status_code >= 500:
            raise BackendUnavailableError(
                "The shared data service encountered an error. Check its "
                "server logs and retry."
            )

        if response.status_code >= 400:
            raise BackendError(
                "The shared data service rejected the request "
                f"(HTTP {response.status_code})."
            )

        try:
            return response.json()
        except ValueError as error:
            raise BackendError(
                "The shared data service returned an invalid response."
            ) from error


def create_backend_client():
    app_env = (get_config_value("APP_ENV") or "local").lower()
    backend_url = get_config_value("BACKEND_API_URL")
    api_key = get_config_value("BACKEND_API_KEY")
    cloud_mode = app_env in {"cloud", "production"}

    if not backend_url:
        if cloud_mode:
            raise BackendConfigurationError(
                "Cloud mode requires BACKEND_API_URL and BACKEND_API_KEY "
                "in Streamlit Secrets."
            )
        return None

    if not api_key:
        raise BackendConfigurationError(
            "BACKEND_API_KEY is required when BACKEND_API_URL is configured."
        )

    try:
        parsed_url = urlsplit(backend_url)
        hostname = (parsed_url.hostname or "").lower()
    except ValueError as error:
        raise BackendConfigurationError(
            "BACKEND_API_URL must be a valid HTTP(S) URL."
        ) from error

    if (
        parsed_url.scheme not in {"http", "https"}
        or not parsed_url.netloc
        or parsed_url.username
        or parsed_url.password
    ):
        raise BackendConfigurationError(
            "BACKEND_API_URL must be a valid HTTP(S) URL without embedded "
            "credentials."
        )

    is_loopback = hostname in {"localhost", "127.0.0.1", "::1"}

    if cloud_mode and (parsed_url.scheme != "https" or is_loopback):
        raise BackendConfigurationError(
            "Cloud mode requires a public HTTPS BACKEND_API_URL; localhost "
            "is not reachable from Streamlit Community Cloud."
        )

    if parsed_url.scheme == "http" and not is_loopback:
        raise BackendConfigurationError(
            "Use HTTPS for non-local BACKEND_API_URL values."
        )

    return BackendClient(backend_url, api_key)
