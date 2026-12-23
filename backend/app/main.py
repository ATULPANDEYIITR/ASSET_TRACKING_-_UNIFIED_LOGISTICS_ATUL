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
from backend.app.core.security import require_api_token, validate_security_configuration
from backend.app.db.database import get_db
from backend.app.services.realtime_service import shutdown_listener
from backend.app.tasks.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_security_configuration()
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
    version="0.9.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )

    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"

    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

protected = [Depends(require_api_token)]

app.include_router(
    assets_router,
    prefix="/api/v1/assets",
    tags=["Assets"],
    dependencies=protected,
)
app.include_router(
    audit_router,
    prefix="/api/v1/audit",
    tags=["Audit"],
    dependencies=protected,
)
app.include_router(
    sync_router,
    prefix="/api/v1/synchronization",
    tags=["Synchronization"],
    dependencies=protected,
)
app.include_router(
    system_router,
    prefix="/api/v1/system",
    tags=["System"],
    dependencies=protected,
)
app.include_router(
    automation_router,
    prefix="/api/v1/automation",
    tags=["Automation"],
    dependencies=protected,
)
app.include_router(
    scheduler_router,
    prefix="/api/v1/automation",
    tags=["Scheduler"],
    dependencies=protected,
)
app.include_router(
    intelligence_api.router,
    dependencies=protected,
)
app.include_router(
    events_api.router,
    dependencies=protected,
)
app.include_router(
    realtime_api.router,
    dependencies=protected,
)


@app.get("/")
def root():
    return {
        "application": "ATUL",
        "full_name": "Asset Tracking & Unified Logistics",
        "status": "online",
        "version": app.version,
        "automation": "enabled" if ENABLE_SCHEDULER else "disabled",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ATUL API"}


@app.get("/api/v1/health/database")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": db.get_bind().dialect.name,
            "connection": "successful",
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable.",
        ) from None
