import hmac

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.config import (
    ALLOWED_INTEGRATION_HOSTS,
    API_AUTH_TOKEN,
    APP_ENV,
    AUTH_REQUIRED,
)

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="ATULBearerToken",
    description="Single-operator bearer token configured with API_AUTH_TOKEN.",
)


def validate_security_configuration() -> None:
    if not AUTH_REQUIRED:
        return

    if len(API_AUTH_TOKEN) < 32:
        raise RuntimeError(
            "API_AUTH_TOKEN must contain at least 32 characters when API authentication is enabled."
        )

    if APP_ENV in {"production", "staging"} and not ALLOWED_INTEGRATION_HOSTS:
        raise RuntimeError(
            "ALLOWED_INTEGRATION_HOSTS must contain approved hosts in production or staging."
        )


def require_api_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if not AUTH_REQUIRED:
        return "development"

    if len(API_AUTH_TOKEN) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is not configured.",
        )

    supplied = (
        credentials.credentials
        if credentials is not None
        and credentials.scheme.lower() == "bearer"
        else ""
    )

    if not supplied or not hmac.compare_digest(supplied, API_AUTH_TOKEN):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return "operator"
