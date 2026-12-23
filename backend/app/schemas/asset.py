from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AssetBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    asset_code: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=255)
    asset_type: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=10000)
    serial_number: str | None = Field(default=None, max_length=255)
    status: str = Field(default="active", min_length=1, max_length=50)
    location: str | None = Field(default=None, max_length=255)
    owner: str | None = Field(default=None, max_length=255)
    purchase_date: datetime | None = None
    purchase_value: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    current_value: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    asset_metadata: dict | None = None


class AssetCreate(AssetBase):
    pass


class AssetUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    asset_code: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=255)
    asset_type: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=10000)
    serial_number: str | None = Field(default=None, max_length=255)
    status: str | None = Field(default=None, min_length=1, max_length=50)
    location: str | None = Field(default=None, max_length=255)
    owner: str | None = Field(default=None, max_length=255)
    purchase_date: datetime | None = None
    purchase_value: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    current_value: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    asset_metadata: dict | None = None

    @model_validator(mode="after")
    def reject_null_required_fields(self):
        for field in ("asset_code", "name", "asset_type", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class AssetResponse(AssetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class AssetListResponse(BaseModel):
    assets: list[AssetResponse]
    total: int
