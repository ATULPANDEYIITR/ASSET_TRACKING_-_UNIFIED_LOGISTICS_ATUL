from backend.app.core.time import utcnow_naive
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.sync_record import SyncRecord


router = APIRouter()


class SyncCompletePayload(BaseModel):
    status_value: Literal["completed", "failed", "cancelled"] = "completed"
    records_found: int = Field(default=0, ge=0)
    records_created: int = Field(default=0, ge=0)
    records_updated: int = Field(default=0, ge=0)
    records_failed: int = Field(default=0, ge=0)
    message: str | None = Field(default=None, max_length=2000)


@router.get("")
def list_sync_records(
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    records = (
        db.query(SyncRecord)
        .order_by(SyncRecord.id.desc())
        .limit(limit)
        .all()
    )

    return {
        "records": [
            {
                "id": item.id,
                "source_name": item.source_name,
                "source_type": item.source_type,
                "status": item.status,
                "records_found": item.records_found,
                "records_created": item.records_created,
                "records_updated": item.records_updated,
                "records_failed": item.records_failed,
                "message": item.message,
                "started_at": item.started_at,
                "completed_at": item.completed_at,
            }
            for item in records
        ],
        "total": len(records),
    }


@router.post("")
def create_sync_record(
    source_name: str = Query(min_length=1, max_length=255),
    source_type: str = Query(min_length=1, max_length=100),
    db: Session = Depends(get_db),
):
    record = SyncRecord(
        source_name=source_name.strip(),
        source_type=source_type.strip(),
        status="running",
        started_at=utcnow_naive(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "status": record.status,
        "message": "Synchronization started.",
    }


@router.put("/{sync_id}/complete")
def complete_sync(
    sync_id: int,
    payload: SyncCompletePayload,
    db: Session = Depends(get_db),
):
    record = db.query(SyncRecord).filter(SyncRecord.id == sync_id).first()
    if record is None:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=404,
            detail="Synchronization record not found.",
        )

    record.status = payload.status_value
    record.records_found = payload.records_found
    record.records_created = payload.records_created
    record.records_updated = payload.records_updated
    record.records_failed = payload.records_failed
    record.message = payload.message
    record.completed_at = utcnow_naive()

    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "status": record.status,
        "completed_at": record.completed_at,
    }
