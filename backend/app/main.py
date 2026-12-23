from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.api import events as events_api
from backend.app.api import intelligence as intelligence_api
from backend.app.api import realtime as realtime_api
from backend.app.api.assets import router as assets_router
from backend.app.api.audit import router as audit_router
from backend.app.api.automation import router as automation_router
from backend.app.api.scheduler import router as scheduler_router
from backend.app.api.sync import router as sync_router
from backend.app.api.system import router as system_router
from backend.app.core.config import CORS_ORIGINS, ENABLE_SCHEDULER
from backend.app.db.database import get_db
from backend.app.services.realtime_service import shutdown_listener
from backend.app.tasks.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    if ENABLE_SCHEDULER:
        start_scheduler()

    try:
        yield
    finally:
        if ENABLE_SCHEDULER:
            stop_scheduler()
        await shutdown_listener()


app = FastAPI(
    title="ATUL - Asset Tracking & Unified Logistics",
    description=(
        "Centralized asset tracking, logistics management, synchronization, "
        "automation, monitoring and analytics platform."
    ),
    version="0.8.2",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(assets_router, prefix="/api/v1/assets", tags=["Assets"])
app.include_router(audit_router, prefix="/api/v1/audit", tags=["Audit"])
app.include_router(
    sync_router,
    prefix="/api/v1/synchronization",
    tags=["Synchronization"],
)
app.include_router(system_router, prefix="/api/v1/system", tags=["System"])
app.include_router(
    automation_router,
    prefix="/api/v1/automation",
    tags=["Automation"],
)
app.include_router(
    scheduler_router,
    prefix="/api/v1/automation",
    tags=["Scheduler"],
)
app.include_router(intelligence_api.router)
app.include_router(events_api.router)
app.include_router(realtime_api.router)


@app.get("/")
def root():
    return {
        "application": "ATUL",
        "full_name": "Asset Tracking & Unified Logistics",
        "status": "online",
        "version": app.version,
        "automation": "enabled" if ENABLE_SCHEDULER else "disabled",
        "integration_engine": "enabled",
        "change_detection": "enabled",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ATUL API",
    }


@app.get("/api/v1/health/database")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database_name = db.get_bind().dialect.name
        return {
            "status": "healthy",
            "database": database_name,
            "connection": "successful",
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable.",
        ) from None
