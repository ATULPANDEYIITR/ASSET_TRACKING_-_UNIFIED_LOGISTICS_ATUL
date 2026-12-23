from backend.app.services import source_registry
from backend.app.services.source_registry import redact_source


def test_redact_source_secrets_from_headers_params_and_url():
    source = {
        "id": "example",
        "url": "https://jsonplaceholder.typicode.com/posts?api_key=secret-value&limit=5",
        "headers": {
            "Authorization": "Bearer secret-value",
            "X-API-Key": "secret-value",
            "Accept": "application/json",
        },
        "params": {
            "access_token": "secret-value",
            "page": 2,
        },
    }

    safe = redact_source(source)

    assert safe["headers"]["Authorization"] == "[REDACTED]"
    assert safe["headers"]["X-API-Key"] == "[REDACTED]"
    assert safe["headers"]["Accept"] == "application/json"
    assert safe["params"]["access_token"] == "[REDACTED]"
    assert safe["params"]["page"] == 2
    assert "secret-value" not in safe["url"]
    assert "Bearer" not in safe["url"]
    assert "api_key=%5BREDACTED%5D" in safe["url"]
    assert source["headers"]["Authorization"] == "Bearer secret-value"


def test_registry_load_accepts_legacy_utf8_bom(tmp_path, monkeypatch):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    config_file = config_dir / "sources.json"
    config_file.write_text('\ufeff{"sources": []}', encoding="utf-8")

    monkeypatch.setattr(source_registry, "CONFIG_DIR", config_dir)
    monkeypatch.setattr(source_registry, "CONFIG_FILE", config_file)

    assert source_registry._load() == {"sources": []}
