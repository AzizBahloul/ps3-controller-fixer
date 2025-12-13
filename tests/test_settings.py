import json
import os
from pathlib import Path


def test_settings_save_and_load(tmp_path, monkeypatch):
    # Force Settings to use a temp HOME
    monkeypatch.setenv("HOME", str(tmp_path))

    from importlib import reload
    import config.settings as settings_module

    reload(settings_module)
    s = settings_module.Settings()

    s.set("RETRY_ATTEMPTS", 7)
    s.set("AI_FALLBACK_ENABLED", False)
    s.save_config()

    cfg_path = Path(tmp_path) / ".ps3_controller_fixer" / "config.json"
    assert cfg_path.exists()
    data = json.loads(cfg_path.read_text())
    assert data["RETRY_ATTEMPTS"] == 7
    assert data["AI_FALLBACK_ENABLED"] is False

    # Reload a fresh Settings and ensure values persisted
    reload(settings_module)
    s2 = settings_module.Settings()
    assert s2.RETRY_ATTEMPTS == 7
    assert s2.AI_FALLBACK_ENABLED is False
