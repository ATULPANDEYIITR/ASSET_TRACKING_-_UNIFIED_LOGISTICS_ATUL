from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.services.http_connector import validate_integration_url
from backend.app.services.source_registry import (
    add_source,
    delete_source,
    get_source,
    list_sources,
    redact_source,
    update_source,
)
from backend.app.services.integration_engine import (
    clear_change_cache,
    get_change_cache,
    run_source,
)
from backend.app.tasks.automation_runner import run_all_sources


router = APIRouter()


class SourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    )
    name: str = Field(min_length=1, max_length=255)
    type: Literal["http_json"] = "http_json"
    url: str = Field(min_length=8, max_length=2048)
    method: Literal["GET"] = "GET"
    headers: dict[str, str] = Field(default_factory=dict)
    params: dict[str, str | int | float | bool] = Field(default_factory=dict)
    timeout: int = Field(default=15, ge=1, le=30)
    enabled: bool = True
    schedule_minutes: int = Field(default=5, ge=1, le=1440)
    asset_mapping: dict[str, str] = Field(default_factory=dict)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        validate_integration_url(value, resolve_dns=False)
        return value

    @field_validator("headers")
    @classmethod
    def validate_headers(cls, value: dict[str, str]) -> dict[str, str]:
        restricted = {
            "host",
            "connection",
            "content-length",
            "transfer-encoding",
            "proxy-authorization",
        }
        for name, header_value in value.items():
            if name.lower() in restricted:
                raise ValueError(f"Header '{name}' is not allowed.")
            if any(char in name or char in header_value for char in "\r\n"):
                raise ValueError("HTTP header names and values cannot contain newlines.")
        return value


class SourceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=255)
    type: Literal["http_json"] | None = None
    url: str | None = Field(default=None, min_length=8, max_length=2048)
    method: Literal["GET"] | None = None
    headers: dict[str, str] | None = None
    params: dict[str, str | int | float | bool] | None = None
    timeout: int | None = Field(default=None, ge=1, le=30)
    enabled: bool | None = None
    schedule_minutes: int | None = Field(default=None, ge=1, le=1440)
    asset_mapping: dict[str, str] | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        if value is not None:
            validate_integration_url(value, resolve_dns=False)
        return value

    @field_validator("headers")
    @classmethod
    def validate_headers(cls, value: dict[str, str] | None) -> dict[str, str] | None:
        if value is None:
            return value
        restricted = {
            "host",
            "connection",
            "content-length",
            "transfer-encoding",
            "proxy-authorization",
        }
        for name, header_value in value.items():
            if name.lower() in restricted:
                raise ValueError(f"Header '{name}' is not allowed.")
            if any(char in name or char in header_value for char in "\r\n"):
                raise ValueError("HTTP header names and values cannot contain newlines.")
        return value


@router.get("/sources")
def get_sources():
    sources = [redact_source(source) for source in list_sources()]
    return {"sources": sources, "total": len(sources)}


@router.post("/sources")
def create_source(source: SourceCreate):
    try:
        result = add_source(source.model_dump())
        return {"success": True, "source": redact_source(result)}
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None


@router.get("/sources/{source_id}")
def get_source_details(source_id: str):
    source = get_source(source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    return redact_source(source)


@router.put("/sources/{source_id}")
def modify_source(source_id: str, updates: SourceUpdate):
    data = updates.model_dump(exclude_unset=True)
    if any(value is None for value in data.values()):
        raise HTTPException(
            status_code=422,
            detail="Source update values cannot be null.",
        )

    result = update_source(source_id, data)
    if result is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    return {"success": True, "source": redact_source(result)}


@router.delete("/sources/{source_id}")
def remove_source(source_id: str):
    if not delete_source(source_id):
        raise HTTPException(status_code=404, detail="Source not found.")
    return {"success": True, "message": "Source deleted."}


@router.post("/run")
def run_automation():
    return {"success": True, "results": run_all_sources()}


@router.post("/run/{source_id}")
def run_single_source(source_id: str):
    source = get_source(source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    return run_source(source)


@router.get("/changes")
def get_changes():
    return {"success": True, "cached_sources": get_change_cache()}


@router.post("/changes/reset")
def reset_changes():
    clear_change_cache()
    return {"success": True, "message": "Change detection cache cleared."}
