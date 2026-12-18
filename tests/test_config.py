from __future__ import annotations

from pathlib import Path

from src.autopilotlab.config import Settings


def _clear_env(monkeypatch) -> None:
    for name in (
        "AUTOPILOT_WORKSPACE",
        "AUTOPILOT_LLM_BASE_URL",
        "AUTOPILOT_LLM_API_KEY",
        "AUTOPILOT_LLM_MODEL",
        "AUTOPILOT_DESKTOP_ALLOW_FALLBACK",
        "AUTOPILOT_LLM_OPTIONAL",
        "AUTOPILOT_DESKTOP_PAUSE",
    ):
        monkeypatch.delenv(name, raising=False)


def test_settings_desktop_and_llm_defaults(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_env(monkeypatch)
    settings = Settings.from_env(tmp_path)
    assert settings.desktop_allow_fallback is True
    assert settings.llm_optional is True
    assert settings.desktop_pause == 0.2


def test_settings_env_overrides_desktop_flags(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_env(monkeypatch)
    monkeypatch.setenv("AUTOPILOT_DESKTOP_ALLOW_FALLBACK", "false")
    monkeypatch.setenv("AUTOPILOT_LLM_OPTIONAL", "0")
    monkeypatch.setenv("AUTOPILOT_DESKTOP_PAUSE", "0.05")
    settings = Settings.from_env(tmp_path)
    assert settings.desktop_allow_fallback is False
    assert settings.llm_optional is False
    assert settings.desktop_pause == 0.05
