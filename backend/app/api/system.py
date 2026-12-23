from backend.app.core.time import utcnow_naive

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.asset import Asset
from backend.app.models.audit_log import AuditLog
from backend.app.models.sync_record import SyncRecord

router = APIRouter()


def _database_name(db: Session) -> str:
    return db.get_bind().dialect.name


@router.get("")
def system_status(db: Session = Depends(get_db)):
    database_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "unhealthy"

    return {
        "application": "ATUL",
        "status": "healthy" if database_status == "healthy" else "degraded",
        "database": _database_name(db),
        "database_status": database_status,
        "backend": "FastAPI",
    }


@router.get("/overview")
def system_overview(db: Session = Depends(get_db)):
    database = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database = "unhealthy"

    return {
        "application": "ATUL",
        "full_name": "Asset Tracking & Unified Logistics",
        "timestamp": utcnow_naive(),
        "database": database,
        "asset_records": db.query(Asset).count(),
        "audit_records": db.query(AuditLog).count(),
        "sync_records": db.query(SyncRecord).count(),
        "backend": "FastAPI",
        "database_engine": _database_name(db),
        "automation": "Ready",
        "scraping": "Scrapy + Playwright",
        "status": "operational" if database == "healthy" else "degraded",
    }


@router.get("/metrics")
def system_metrics(db: Session = Depends(get_db)):
    return {
        "assets": db.query(Asset).count(),
        "audit_logs": db.query(AuditLog).count(),
        "synchronizations": db.query(SyncRecord).count(),
        "completed_syncs": (
            db.query(SyncRecord)
            .filter(SyncRecord.status == "completed")
            .count()
        ),
        "failed_syncs": (
            db.query(SyncRecord)
            .filter(SyncRecord.status == "failed")
            .count()
        ),
        "running_syncs": (
            db.query(SyncRecord)
            .filter(SyncRecord.status == "running")
            .count()
        ),
    }
