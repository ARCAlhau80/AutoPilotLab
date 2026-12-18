"""Ferramenta desktop: fachada para a escada UIA/pywinauto -> fallback PyAutoGUI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from .desktop import DesktopAdapter, DesktopRouter


class DesktopToolError(Exception):
    """Erro da automacao desktop."""


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


class DesktopTool:
    """Notificacoes/abertura de arquivos (legado) + acoes da escada desktop."""

    def __init__(
        self,
        *,
        default_pause: float = 0.2,
        router: DesktopRouter | None = None,
        uia_adapter: DesktopAdapter | None = None,
        pyautogui_adapter: DesktopAdapter | None = None,
        allow_fallback: bool = True,
    ) -> None:
        self.default_pause = default_pause
        self.router = router or DesktopRouter(
            uia_adapter=uia_adapter,
            pyautogui_adapter=pyautogui_adapter,
            default_allow_fallback=allow_fallback,
        )

    def _open_path(self, path: Path) -> None:
        if not path.is_file():
            raise DesktopToolError("Arquivo nao encontrado para abrir.")
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=False)
        else:
            subprocess.run(["xdg-open", str(path)], check=False)

    def notify_or_open(
        self,
        *,
        path: Path | None = None,
        display_path: str | None = None,
        message: str | None = None,
    ) -> dict[str, Any]:
        """Acao legada: alerta PyAutoGUI e/ou abre o arquivo no aplicativo padrao."""
        actions: list[str] = []
        if message:
            self.router.notify(str(message)[:1000], title="AutoPilotLab")
            actions.append("alert")
        if path is not None:
            self._open_path(path)
            actions.append("open")
        if not actions:
            raise DesktopToolError("Informe path ou message para a acao desktop.")
        return {
            "actions": actions,
            "path": display_path or (path.name if path else None),
            "message": message,
        }

    def copy_paste_demo(self, text: str = "AutoPilotLab", pause: float | None = None) -> dict[str, Any]:
        """Acao legada: digita texto na janela em foco via fallback PyAutoGUI."""
        safe_text = (text if text is not None else "AutoPilotLab")[:200] or "AutoPilotLab"
        result = self.router.pyautogui.type_text("", safe_text, pause=pause)
        return {
            "action": "write_demo",
            "chars": int(result.get("chars", len(safe_text))) if isinstance(result, dict) else len(safe_text),
            "pause": getattr(self.router.pyautogui, "PAUSE", 0.5),
        }

    def desktop_action(
        self,
        action: str,
        *,
        window_title: str | None = None,
        control_name: str | None = None,
        automation_id: str | None = None,
        value: Any = None,
        path: Path | None = None,
        display_path: str | None = None,
        allow_fallback: bool | None = None,
        pause: float | None = None,
        clear: bool = False,
    ) -> dict[str, Any]:
        """Executa uma subacao desktop_action via DesktopRouter (UIA -> PyAutoGUI)."""
        safe_action = str(action or "").strip().lower()

        if safe_action == "open_app":
            app_name = _as_text(value).strip()
            if not app_name:
                raise DesktopToolError("desktop_action open_app exige value com o aplicativo.")
            result = self.router.open_app(
                app_name,
                path=path,
                window_title=window_title,
                allow_fallback=allow_fallback,
            )
            if display_path:
                result["path"] = display_path
            return result

        if safe_action == "click_control":
            if not window_title:
                raise DesktopToolError("desktop_action click_control exige window_title.")
            if not (control_name or automation_id):
                raise DesktopToolError(
                    "desktop_action click_control exige control_name ou automation_id."
                )
            return self.router.click(
                window_title,
                control_name,
                automation_id=automation_id,
                allow_fallback=allow_fallback,
            )

        if safe_action == "type_text":
            if not window_title:
                raise DesktopToolError("desktop_action type_text exige window_title.")
            text = _as_text(value)
            return self.router.type_text(
                window_title,
                text,
                control_name=control_name,
                automation_id=automation_id,
                clear=clear,
                pause=pause if pause is not None else self.default_pause,
                allow_fallback=allow_fallback,
            )

        if safe_action == "read_control":
            if not window_title:
                raise DesktopToolError("desktop_action read_control exige window_title.")
            return self.router.read_text(
                window_title,
                control_name=control_name,
                automation_id=automation_id,
                allow_fallback=allow_fallback,
            )

        if safe_action == "notify":
            message = _as_text(value).strip() or "AutoPilotLab"
            return self.router.notify(message[:1000], title="AutoPilotLab")

        raise DesktopToolError(
            "desktop_action desconhecida. Use open_app, click_control, type_text, read_control ou notify."
        )


__all__ = ["DesktopTool", "DesktopToolError"]
