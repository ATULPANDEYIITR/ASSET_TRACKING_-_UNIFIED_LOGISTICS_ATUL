import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)

BASE_DIR = Path(__file__).resolve().parent.parent

_DEFAULT_DATABASE_URL = (
    "postgresql+psycopg://atul:atul_dev_password@127.0.0.1:5433/atul"
)

DATABASE_URL = os.getenv("DATABASE_URL", "").strip() or _DEFAULT_DATABASE_URL

CORS_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        (
            "http://localhost:5173,"
            "http://127.0.0.1:5173,"
            "http://localhost:5500,"
            "http://127.0.0.1:5500"
        ),
    ).split(",")
    if origin.strip()
)

ENABLE_SCHEDULER = os.getenv("ENABLE_SCHEDULER", "false").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
