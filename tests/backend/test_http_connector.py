import ipaddress
from unittest.mock import Mock

import pytest

from backend.app.services import http_connector


def test_rejects_non_http_scheme():
    with pytest.raises(ValueError, match="HTTP and HTTPS"):
        http_connector.validate_integration_url("file:///etc/passwd")


def test_rejects_localhost_and_private_ip(monkeypatch):
    monkeypatch.setattr(http_connector, "ALLOWED_INTEGRATION_HOSTS", frozenset())
    with pytest.raises(ValueError, match="Local"):
        http_connector.validate_integration_url("http://localhost/data")

    with pytest.raises(ValueError, match="non-public"):
        http_connector.validate_integration_url("http://127.0.0.1/data")


def test_rejects_host_not_in_allowlist(monkeypatch):
    monkeypatch.setattr(
        http_connector,
        "ALLOWED_INTEGRATION_HOSTS",
        frozenset({"jsonplaceholder.typicode.com"}),
    )
    with pytest.raises(ValueError, match="ALLOWED_INTEGRATION_HOSTS"):
        http_connector.validate_integration_url(
            "https://example.com/data",
            resolve_dns=False,
        )


def test_rejects_dns_answer_that_contains_private_address(monkeypatch):
    monkeypatch.setattr(
        http_connector,
        "ALLOWED_INTEGRATION_HOSTS",
        frozenset(),
    )
    monkeypatch.setattr(
        http_connector.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443)),
            (2, 1, 6, "", ("10.0.0.5", 443)),
        ],
    )
    with pytest.raises(ValueError, match="non-public"):
        http_connector.validate_integration_url("https://example.com/data")


def test_fetch_http_disables_redirects(monkeypatch):
    monkeypatch.setattr(
        http_connector,
        "ALLOWED_INTEGRATION_HOSTS",
        frozenset({"jsonplaceholder.typicode.com"}),
    )
    monkeypatch.setattr(
        http_connector.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443)),
        ],
    )

    response = Mock()
    response.status_code = 302
    response.headers = {"location": "http://127.0.0.1/admin"}
    response.is_redirect = True
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)

    session = Mock()
    session.trust_env = True
    session.get.return_value = response
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(http_connector.requests, "Session", lambda: session)

    with pytest.raises(http_connector.IntegrationRequestError, match="redirects are disabled"):
        http_connector.fetch_http("https://jsonplaceholder.typicode.com/posts")

    assert session.trust_env is False
    assert session.get.call_args.kwargs["allow_redirects"] is False


def test_fetch_http_enforces_response_size_limit(monkeypatch):
    monkeypatch.setattr(
        http_connector,
        "ALLOWED_INTEGRATION_HOSTS",
        frozenset({"jsonplaceholder.typicode.com"}),
    )
    monkeypatch.setattr(
        http_connector.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 443)),
        ],
    )
    monkeypatch.setattr(http_connector, "MAX_INTEGRATION_RESPONSE_BYTES", 1024)

    response = Mock()
    response.status_code = 200
    response.headers = {"content-type": "application/json"}
    response.encoding = "utf-8"
    response.iter_content.return_value = [b"x" * 2048]
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)

    session = Mock()
    session.trust_env = True
    session.get.return_value = response
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(http_connector.requests, "Session", lambda: session)

    with pytest.raises(http_connector.IntegrationRequestError, match="size limit"):
        http_connector.fetch_http("https://jsonplaceholder.typicode.com/posts")



def test_production_source_urls_require_https(monkeypatch):
    monkeypatch.setattr(http_connector, "APP_ENV", "production")
    monkeypatch.setattr(
        http_connector,
        "ALLOWED_INTEGRATION_HOSTS",
        frozenset({"jsonplaceholder.typicode.com"}),
    )

    with pytest.raises(ValueError, match="HTTPS"):
        http_connector.validate_integration_url(
            "http://jsonplaceholder.typicode.com/posts",
            resolve_dns=False,
        )
