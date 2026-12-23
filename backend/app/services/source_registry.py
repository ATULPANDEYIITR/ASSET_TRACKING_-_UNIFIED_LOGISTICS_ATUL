import json
import os
import re
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = PROJECT_ROOT / "config"
CONFIG_FILE = CONFIG_DIR / "sources.json"

_lock = Lock()

_SECRET_MARKERS = (
    "authorization",
    "cookie",
    "password",
    "secret",
    "token",
    "credential",
    "api_key",
    "apikey",
    "access_key",
    "private_key",
)


def _is_secret_name(name) -> bool:
    normalized = re.sub(r"[^a-z0-9_]", "", str(name).lower())
    return any(marker in normalized for marker in _SECRET_MARKERS)


def redact_source(source):
    """Return a source safe for API responses without altering stored secrets."""
    safe = dict(source)
    safe_headers = {}

    for name, value in (source.get("headers") or {}).items():
        safe_headers[name] = "[REDACTED]" if _is_secret_name(name) else value

    safe_params = {}
    for name, value in (source.get("params") or {}).items():
        safe_params[name] = "[REDACTED]" if _is_secret_name(name) else value

    safe["headers"] = safe_headers
    safe["params"] = safe_params

    raw_url = safe.get("url")
    if raw_url:
        try:
            parsed = urlsplit(raw_url)
            query = [
                (name, "[REDACTED]" if _is_secret_name(name) else value)
                for name, value in parse_qsl(parsed.query, keep_blank_values=True)
            ]
            hostname = parsed.hostname or ""
            if ":" in hostname and not hostname.startswith("["):
                hostname = f"[{hostname}]"
            try:
                port = parsed.port
            except ValueError:
                port = None
            safe_netloc = f"{hostname}:{port}" if port else hostname
            safe["url"] = urlunsplit(
                (parsed.scheme, safe_netloc, parsed.path, urlencode(query), "")
            )
        except ValueError:
            safe["url"] = "[INVALID URL]"

    return safe


def _ensure_config():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(
            json.dumps({"sources": []}, indent=2),
            encoding="utf-8",
        )


def _load():
    _ensure_config()
    try:
        # The checked-in source registry may contain a UTF-8 BOM from older
        # Windows editors. utf-8-sig reads both BOM and non-BOM files.
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Source registry could not be read.") from exc

    if not isinstance(data, dict) or not isinstance(data.get("sources"), list):
        raise RuntimeError("Source registry has an invalid format.")

    return data


def _save(data):
    _ensure_config()
    temporary = CONFIG_FILE.with_suffix(".json.tmp")
    try:
        temporary.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        try:
            os.chmod(temporary, 0o600)
        except OSError:
            pass
        temporary.replace(CONFIG_FILE)
        try:
            os.chmod(CONFIG_FILE, 0o600)
        except OSError:
            pass
    finally:
        if temporary.exists():
            temporary.unlink()


def list_sources():
    with _lock:
        return _load()["sources"]


def get_source(source_id):
    for source in list_sources():
        if source.get("id") == source_id:
            return source
    return None


def add_source(source):
    with _lock:
        data = _load()
        sources = data["sources"]

        if any(existing.get("id") == source.get("id") for existing in sources):
            raise ValueError("Source ID already exists.")

        sources.append(source)
        _save(data)
        return source


def update_source(source_id, updates):
    with _lock:
        data = _load()
        for source in data["sources"]:
            if source.get("id") == source_id:
                source.update(updates)
                _save(data)
                return source
    return None


def delete_source(source_id):
    with _lock:
        data = _load()
        original = data["sources"]
        filtered = [
            source for source in original
            if source.get("id") != source_id
        ]

        if len(filtered) == len(original):
            return False

        data["sources"] = filtered
        _save(data)
        return True


def source_count():
    return len(list_sources())
