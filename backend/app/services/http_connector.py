import ipaddress
import json
import socket
import time
from urllib.parse import urlsplit

import requests

from backend.app.core.config import (
    ALLOWED_INTEGRATION_HOSTS,
    APP_ENV,
    MAX_INTEGRATION_RESPONSE_BYTES,
)


class IntegrationRequestError(RuntimeError):
    """Safe, user-facing error for a rejected or unsuccessful source request."""


def validate_integration_url(url: str, *, resolve_dns: bool = True) -> str:
    """Validate an external source URL before it can be requested.

    Only public HTTP(S) destinations on standard ports are accepted. Hostnames
    must also be present in ALLOWED_INTEGRATION_HOSTS when that list is set.
    Every DNS answer is checked to prevent mixed public/private answers.
    """
    if not isinstance(url, str) or not url or len(url) > 2048:
        raise ValueError("Source URL must be a non-empty URL under 2048 characters.")

    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        raise ValueError("Source URL is invalid.") from None

    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS source URLs are allowed.")

    if APP_ENV in {"production", "staging"} and scheme != "https":
        raise ValueError("Production integrations must use HTTPS.")

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Credentials must not be embedded in source URLs.")

    if parsed.fragment:
        raise ValueError("Source URLs must not contain fragments.")

    raw_host = parsed.hostname
    if not raw_host:
        raise ValueError("Source URL must contain a hostname.")

    try:
        host = raw_host.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError:
        raise ValueError("Source hostname is invalid.") from None

    if (
        host == "localhost"
        or host.endswith((".localhost", ".local", ".internal", ".home"))
        or "." not in host
    ):
        raise ValueError("Local and single-label hostnames are not allowed.")

    expected_port = 443 if scheme == "https" else 80
    if port is not None and port != expected_port:
        raise ValueError("Only standard HTTP and HTTPS ports are allowed.")

    if ALLOWED_INTEGRATION_HOSTS and host not in ALLOWED_INTEGRATION_HOSTS:
        raise ValueError("Source hostname is not present in ALLOWED_INTEGRATION_HOSTS.")

    try:
        literal_ip = ipaddress.ip_address(host)
    except ValueError:
        literal_ip = None

    if literal_ip is not None:
        addresses = [literal_ip]
    elif resolve_dns:
        try:
            results = socket.getaddrinfo(
                host,
                port or expected_port,
                type=socket.SOCK_STREAM,
            )
        except OSError:
            raise ValueError("Source hostname could not be resolved.") from None

        addresses = []
        for result in results:
            try:
                addresses.append(ipaddress.ip_address(result[4][0]))
            except (ValueError, IndexError):
                raise ValueError("Source hostname resolved to an invalid address.") from None

        if not addresses:
            raise ValueError("Source hostname did not resolve to an address.")

    else:
        return host

    if any(not address.is_global for address in addresses):
        raise ValueError("Source hostname resolves to a non-public IP address.")

    return host


def fetch_http(
    url,
    method="GET",
    headers=None,
    params=None,
    timeout=15,
    retries=2,
):
    host = validate_integration_url(url, resolve_dns=True)

    if method.upper() != "GET":
        raise ValueError("External asset sources support GET requests only.")

    if MAX_INTEGRATION_RESPONSE_BYTES < 1024:
        raise RuntimeError("MAX_INTEGRATION_RESPONSE_BYTES must be at least 1024.")

    request_headers = {}
    for name, value in (headers or {}).items():
        header_name = str(name).strip()
        if header_name.lower() in {
            "host",
            "connection",
            "content-length",
            "transfer-encoding",
            "proxy-authorization",
        }:
            raise ValueError("Source contains a restricted HTTP header.")
        if "\r" in header_name or "\n" in header_name:
            raise ValueError("Source contains an invalid HTTP header name.")
        if "\r" in str(value) or "\n" in str(value):
            raise ValueError("Source contains an invalid HTTP header value.")
        request_headers[header_name] = str(value)

    bounded_timeout = max(1, min(int(timeout), 30))
    bounded_retries = max(1, min(int(retries), 3))
    last_error = "request failed"

    for attempt in range(1, bounded_retries + 1):
        try:
            with requests.Session() as session:
                # Ignore proxy variables inherited from the host environment.
                session.trust_env = False

                with session.get(
                    url,
                    headers=request_headers,
                    params=params or {},
                    timeout=(5, bounded_timeout),
                    allow_redirects=False,
                    stream=True,
                ) as response:
                    if 300 <= response.status_code < 400:
                        raise IntegrationRequestError(
                            "External source redirects are disabled."
                        )

                    if response.status_code >= 400:
                        raise IntegrationRequestError(
                            f"External source returned HTTP {response.status_code}."
                        )

                    content_length = response.headers.get("content-length")
                    if content_length:
                        try:
                            if int(content_length) > MAX_INTEGRATION_RESPONSE_BYTES:
                                raise IntegrationRequestError(
                                    "External source response exceeds the configured size limit."
                                )
                        except ValueError:
                            raise IntegrationRequestError(
                                "External source returned an invalid content length."
                            ) from None

                    body = bytearray()
                    for chunk in response.iter_content(chunk_size=65536):
                        if not chunk:
                            continue
                        body.extend(chunk)
                        if len(body) > MAX_INTEGRATION_RESPONSE_BYTES:
                            raise IntegrationRequestError(
                                "External source response exceeds the configured size limit."
                            )

                    response.encoding = response.encoding or "utf-8"
                    response_text = bytes(body).decode(
                        response.encoding,
                        errors="replace",
                    )

                    content_type = response.headers.get(
                        "content-type",
                        "",
                    ).lower()
                    data = None

                    if "application/json" in content_type or "+json" in content_type:
                        try:
                            data = json.loads(response_text)
                        except json.JSONDecodeError:
                            raise IntegrationRequestError(
                                "External source returned invalid JSON."
                            ) from None

                    return {
                        "success": True,
                        "host": host,
                        "status_code": response.status_code,
                        "text": response_text,
                        "data": data,
                        "attempt": attempt,
                    }

        except IntegrationRequestError:
            raise
        except (requests.RequestException, OSError) as exc:
            last_error = type(exc).__name__
            if attempt < bounded_retries:
                time.sleep(min(2 ** (attempt - 1), 2))

    raise IntegrationRequestError(
        f"External source request failed after {bounded_retries} attempt(s) ({last_error})."
    )
