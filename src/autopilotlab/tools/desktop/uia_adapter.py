"""Adapter UIA (pywinauto backend="uia") para aplicativos nativos do Windows.

A importacao do pywinauto e *lazy*: em Linux/CI ou maquinas sem pywinauto o
adapter levanta DesktopUnavailableError e o DesktopRouter decide o fallback.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .base import (
    DesktopAdapter,
    DesktopControlNotFoundError,
    DesktopError,
    DesktopUnavailableError,
    DesktopWindowNotFoundError,
)

_EDIT_CONTROL_TYPES = {"edit", "document"}
_EDIT_CLASS_HINTS = ("edit", "richedit", "texteditor", "scintilla")
_INVOKABLE_CONTROL_TYPES = {"button", "menuitem", "checkbox", "radiobutton", "tabitem", "hyperlink"}
_TYPE_KEYS_SPECIALS = set("+^%~(){}[]")


def escape_type_keys(text: str) -> str:
    """Escapa caracteres especiais do parser de teclado do pywinauto."""
    parts: list[str] = []
    for char in text:
        if char in _TYPE_KEYS_SPECIALS:
            parts.append("{" + char + "}")
        else:
            parts.append(char)
    return "".join(parts)


def _info_attr(wrapper: Any, name: str) -> str:
    info = getattr(wrapper, "element_info", None)
    value = getattr(info, name, "") if info is not None else ""
    return str(value or "")


class UiaDesktopAdapter(DesktopAdapter):
    """Nivel 1 da escada: enxerga a arvore UIA (controles reais, sem coordenadas)."""

    name = "uia"

    def __init__(self, *, timeout: float = 10.0, max_descendants: int = 800, max_text_chars: int = 20000) -> None:
        self.timeout = max(0.5, min(float(timeout), 60.0))
        self.max_descendants = max(10, min(int(max_descendants), 5000))
        self.max_text_chars = max(100, min(int(max_text_chars), 500000))

    def _load_application(self):
        if not sys.platform.startswith("win"):
            raise DesktopUnavailableError(
                "UIA (pywinauto) esta disponivel apenas no Windows com interface grafica."
            )
        try:
            from pywinauto import Application  # type: ignore
        except Exception as exc:  # noqa: BLE001 - import opcional pode falhar por ambiente
            raise DesktopUnavailableError(
                "pywinauto nao esta instalado ou indisponivel; instale requirements.txt no Windows."
            ) from exc
        return Application

    def _connect(self, window_title: str) -> tuple[Any, Any]:
        title_pattern = (window_title or "").strip()
        if not title_pattern:
            raise DesktopWindowNotFoundError("Informe window_title para localizar a janela UIA.")
        try:
            re.compile(title_pattern)
        except re.error as exc:
            raise DesktopError("window_title contem regex invalido.") from exc

        Application = self._load_application()
        try:
            app = Application(backend="uia").connect(title_re=title_pattern, timeout=self.timeout)
        except Exception as exc:  # noqa: BLE001 - erros do pywinauto variam por versao
            if isinstance(exc, DesktopError):
                raise
            raise DesktopWindowNotFoundError("Janela UIA nao encontrada para o window_title informado.") from exc
        try:
            window = app.window(title_re=title_pattern, found_index=0).wrapper_object()
        except Exception as exc:  # noqa: BLE001
            raise DesktopWindowNotFoundError("Janela UIA nao encontrada para o window_title informado.") from exc
        return app, window

    def _descendants(self, window: Any) -> list[Any]:
        try:
            items = list(window.descendants())
        except Exception:  # noqa: BLE001
            return []
        return items[: self.max_descendants]

    @staticmethod
    def _is_edit_like(wrapper: Any) -> bool:
        control_type = _info_attr(wrapper, "control_type").strip().lower()
        if control_type in _EDIT_CONTROL_TYPES:
            return True
        class_name = _info_attr(wrapper, "class_name").strip().lower()
        return any(hint in class_name for hint in _EDIT_CLASS_HINTS)

    def _find_control(
        self,
        window: Any,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
        edit_like_only: bool = False,
    ) -> Any:
        wanted_name = (control_name or "").strip().lower()
        wanted_id = (automation_id or "").strip().lower()
        candidates = [
            item
            for item in self._descendants(window)
            if not edit_like_only or self._is_edit_like(item)
        ]

        def _match(item: Any) -> int | None:
            name = _info_attr(item, "name").strip().lower()
            auto_id = _info_attr(item, "automation_id").strip().lower()
            class_name = _info_attr(item, "class_name").strip().lower()
            if wanted_id:
                if auto_id == wanted_id:
                    return 0
                if not wanted_name and name == wanted_id:
                    return 1
                return None
            if not wanted_name:
                return 0 if edit_like_only else None
            if name == wanted_name:
                return 0
            if auto_id == wanted_name:
                return 1
            if class_name == wanted_name:
                return 2
            return None

        best: tuple[int, int, Any] | None = None
        for index, item in enumerate(candidates):
            score = _match(item)
            if score is not None and (best is None or (score, index) < (best[0], best[1])):
                best = (score, index, item)
        if best is not None:
            return best[2]

        # Segunda passada mais tolerante: contem no nome (ex.: "Salvar como" em botoes nomeados).
        if wanted_name:
            for item in candidates:
                name = _info_attr(item, "name").strip().lower()
                if name and wanted_name in name:
                    return item
                auto_id = _info_attr(item, "automation_id").strip().lower()
                if auto_id and wanted_name in auto_id:
                    return item

        if edit_like_only and not wanted_name and not wanted_id:
            raise DesktopControlNotFoundError("Nenhum controle de texto editavel encontrado na janela UIA.")
        label = control_name or automation_id or "(sem nome)"
        raise DesktopControlNotFoundError(f"Controle UIA nao encontrado: {label}")

    def open_app(
        self,
        app: str,
        *,
        path: Path | None = None,
        window_title: str | None = None,
    ) -> dict[str, Any]:
        Application = self._load_application()
        app_name = (app or "").strip()
        if not app_name:
            raise DesktopError("Informe o aplicativo (app) para open_app.")
        command = [app_name]
        if path is not None:
            command.append(str(path))
        cmd_line = subprocess.list2cmdline(command)
        try:
            uia_app = Application(backend="uia").start(cmd_line, wait_for_idle=False)
        except Exception as exc:  # noqa: BLE001
            raise DesktopError("Nao foi possivel abrir o aplicativo via UIA.") from exc
        result: dict[str, Any] = {
            "action": "open_app",
            "adapter": self.name,
            "app": app_name,
            "path": path.name if path else None,
            "started": True,
            "pid": getattr(uia_app, "process", None),
        }
        if window_title:
            try:
                _, window = self._connect(window_title)
                window.set_focus()
                result["window_title"] = window_title
                result["focused"] = True
            except DesktopError:
                result["window_title"] = window_title
                result["focused"] = False
        return result

    def focus(self, window_title: str) -> dict[str, Any]:
        _, window = self._connect(window_title)
        try:
            window.set_focus()
        except Exception as exc:  # noqa: BLE001
            raise DesktopError("Nao foi possivel focar a janela UIA.") from exc
        return {"action": "focus", "adapter": self.name, "window_title": window_title, "focused": True}

    def list_controls(self, window_title: str) -> dict[str, Any]:
        _, window = self._connect(window_title)
        controls: list[dict[str, str]] = []
        seen: set[tuple[str, str, str]] = set()
        for wrapper in self._descendants(window):
            item = {
                "name": _info_attr(wrapper, "name"),
                "control_type": _info_attr(wrapper, "control_type"),
                "automation_id": _info_attr(wrapper, "automation_id"),
                "class_name": _info_attr(wrapper, "class_name"),
            }
            key = (item["name"], item["control_type"], item["automation_id"])
            if key == ("", "", ""):
                continue
            if key in seen:
                continue
            seen.add(key)
            controls.append(item)
            if len(controls) >= 200:
                break
        return {
            "action": "list_controls",
            "adapter": self.name,
            "window_title": window_title,
            "controls": controls,
            "count": len(controls),
        }

    def click(
        self,
        window_title: str,
        control_name: str | None = None,
        *,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        _, window = self._connect(window_title)
        control = self._find_control(window, control_name=control_name, automation_id=automation_id)
        control_type = _info_attr(control, "control_type")
        name = _info_attr(control, "name") or (control_name or "")
        auto_id = _info_attr(control, "automation_id") or (automation_id or "")
        via = ""
        try:
            if control_type.strip().lower() in _INVOKABLE_CONTROL_TYPES and hasattr(control, "invoke"):
                control.invoke()
                via = "invoke"
            else:
                control.click_input()
                via = "click_input"
        except Exception:
            try:
                control.click_input()
                via = "click_input"
            except Exception as exc:  # noqa: BLE001
                raise DesktopError("Nao foi possivel acionar o controle UIA.") from exc
        return {
            "action": "click",
            "adapter": self.name,
            "window_title": window_title,
            "control_name": name[:120],
            "automation_id": auto_id[:120],
            "via": via,
        }

    def type_text(
        self,
        window_title: str,
        text: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
        clear: bool = False,
        pause: float | None = None,
    ) -> dict[str, Any]:
        _, window = self._connect(window_title)
        has_locator = bool((control_name or "").strip() or (automation_id or "").strip())
        if has_locator:
            control = self._find_control(window, control_name=control_name, automation_id=automation_id)
        else:
            control = self._find_control(window, edit_like_only=True)
        safe_text = "" if text is None else str(text)
        key_pause = None if pause is None else max(0.0, min(float(pause), 0.5))
        via = "type_keys"
        try:
            control.set_focus()
        except Exception:  # noqa: BLE001 - alguns controles ja estao em foco
            pass
        if clear:
            set_edit_text = getattr(control, "set_edit_text", None)
            if callable(set_edit_text):
                try:
                    set_edit_text(safe_text)
                    via = "set_edit_text"
                except Exception:
                    via = "type_keys"
            if via == "type_keys":
                try:
                    control.type_keys("^a{DELETE}", pause=key_pause)
                except Exception as exc:  # noqa: BLE001
                    raise DesktopError("Nao foi possivel limpar o controle UIA.") from exc
        if via != "set_edit_text":
            escaped = escape_type_keys(safe_text)
            try:
                control.type_keys(
                    escaped,
                    pause=key_pause,
                    with_spaces=True,
                    with_tabs=True,
                    with_newlines=True,
                )
            except Exception as exc:  # noqa: BLE001
                raise DesktopError("Nao foi possivel digitar no controle UIA.") from exc
        return {
            "action": "type_text",
            "adapter": self.name,
            "window_title": window_title,
            "control_name": (_info_attr(control, "name") or control_name or "")[:120],
            "automation_id": (_info_attr(control, "automation_id") or automation_id or "")[:120],
            "chars": len(safe_text),
            "clear": bool(clear),
            "via": via,
        }

    def read_text(
        self,
        window_title: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        _, window = self._connect(window_title)
        has_locator = bool((control_name or "").strip() or (automation_id or "").strip())
        if has_locator:
            control = self._find_control(window, control_name=control_name, automation_id=automation_id)
        else:
            control = self._find_control(window, edit_like_only=True)
        text = ""
        try:
            text = control.window_text()
        except Exception:  # noqa: BLE001
            text = ""
        if not text:
            get_value = getattr(control, "get_value", None)
            if callable(get_value):
                try:
                    text = get_value()
                except Exception:  # noqa: BLE001
                    text = ""
        if not isinstance(text, str):
            text = "" if text is None else str(text)
        text = text[: self.max_text_chars]
        return {
            "action": "read_text",
            "adapter": self.name,
            "window_title": window_title,
            "control_name": (_info_attr(control, "name") or control_name or "")[:120],
            "automation_id": (_info_attr(control, "automation_id") or automation_id or "")[:120],
            "value": text,
            "chars": len(text),
        }


__all__ = ["UiaDesktopAdapter", "escape_type_keys"]
