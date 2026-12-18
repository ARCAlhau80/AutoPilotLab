from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.autopilotlab.config import Settings
from src.autopilotlab.executor import Executor
from src.autopilotlab.offline_planner import build_training_demo_plan
from src.autopilotlab.schemas import ActionType, DesktopAction, Plan
from src.autopilotlab.tools.desktop import (
    FALLBACK_LOG_MESSAGE,
    DesktopAdapter,
    DesktopControlNotFoundError,
    DesktopError,
    DesktopFallbackUnsupportedError,
    DesktopRouter,
    DesktopUnavailableError,
    DesktopWindowNotFoundError,
    PyAutoGuiDesktopAdapter,
    UiaDesktopAdapter,
)
from src.autopilotlab.tools.desktop_tool import DesktopTool, DesktopToolError
from src.autopilotlab.tools.docs.excel_adapter import ExcelAdapter

from conftest import FakeDesktopTool, FakeWebTool

ROOT = Path(__file__).resolve().parent.parent


def _settings(tmp_path: Path) -> Settings:
    return Settings(workspace_dir=tmp_path, llm_api_key=None)


class StubAdapter(DesktopAdapter):
    """Adapter fake que registra chamadas e pode simular falhas por operacao."""

    def __init__(
        self,
        name: str,
        *,
        errors: dict[str, Exception] | None = None,
        control_text: str = "conteudo lido",
    ) -> None:
        self.name = name
        self.errors = errors or {}
        self.control_text = control_text
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def _call(self, op: str, *args: Any, **kwargs: Any) -> None:
        self.calls.append((op, args, kwargs))
        if op in self.errors:
            raise self.errors[op]

    def open_app(self, app: str, *, path: Path | None = None, window_title: str | None = None) -> dict[str, Any]:
        self._call("open_app", app, path=path, window_title=window_title)
        return {"action": "open_app", "adapter": self.name, "app": app, "path": path.name if path else None}

    def focus(self, window_title: str) -> dict[str, Any]:
        self._call("focus", window_title)
        return {"action": "focus", "adapter": self.name, "window_title": window_title, "focused": True}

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
        self._call("type_text", window_title, text, control_name=control_name, automation_id=automation_id, clear=clear, pause=pause)
        return {"action": "type_text", "adapter": self.name, "window_title": window_title, "chars": len(text)}

    def click(
        self,
        window_title: str,
        control_name: str | None = None,
        *,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        self._call("click", window_title, control_name, automation_id=automation_id)
        return {
            "action": "click",
            "adapter": self.name,
            "window_title": window_title,
            "control_name": control_name or automation_id or "",
        }

    def read_text(
        self,
        window_title: str,
        *,
        control_name: str | None = None,
        automation_id: str | None = None,
    ) -> dict[str, Any]:
        self._call("read_text", window_title, control_name=control_name, automation_id=automation_id)
        return {
            "action": "read_text",
            "adapter": self.name,
            "window_title": window_title,
            "value": self.control_text,
            "chars": len(self.control_text),
        }

    def list_controls(self, window_title: str) -> dict[str, Any]:
        self._call("list_controls", window_title)
        return {
            "action": "list_controls",
            "adapter": self.name,
            "window_title": window_title,
            "controls": [{"name": "Botao", "control_type": "Button"}],
            "count": 1,
        }

    def notify(self, message: str, *, title: str = "AutoPilotLab") -> dict[str, Any]:
        self._call("notify", message, title=title)
        return {"action": "notify", "adapter": self.name, "title": title, "message": message, "displayed": True}


def _capturing_logger(name: str) -> tuple[logging.Logger, list[logging.LogRecord]]:
    records: list[logging.LogRecord] = []

    class _Handler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record)

    logger = logging.getLogger(name)
    logger.handlers = [_Handler()]
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    return logger, records


# ---------------------------------------------------------------------------
# DesktopRouter
# ---------------------------------------------------------------------------


def test_router_prefers_uia_without_calling_fallback() -> None:
    uia = StubAdapter("uia")
    py = StubAdapter("pyautogui")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py)
    result = router.click(".*Notepad.*", "Salvar")
    assert result["adapter"] == "uia"
    assert [call[0] for call in uia.calls] == ["click"]
    assert py.calls == []
    assert router.fallback_events == []


def test_router_logs_exact_fallback_message_when_control_missing() -> None:
    logger, records = _capturing_logger("test.router.fallback")
    uia = StubAdapter("uia", errors={"click": DesktopControlNotFoundError("controle ausente")})
    py = StubAdapter("pyautogui")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py, logger=logger)
    result = router.click(".*Notepad.*", "BotaoInexistente")
    assert result["adapter"] == "pyautogui"
    assert py.calls[0][0] == "click"
    assert any(record.getMessage() == FALLBACK_LOG_MESSAGE for record in records)
    assert FALLBACK_LOG_MESSAGE == "[DESKTOP] UIA não encontrou o controle -> usando fallback PyAutoGUI."
    assert len(router.fallback_events) == 1
    assert router.fallback_events[0]["operation"] == "click"


def test_router_respects_allow_fallback_false() -> None:
    logger, records = _capturing_logger("test.router.no_fallback")
    uia = StubAdapter("uia", errors={"click": DesktopControlNotFoundError("controle ausente")})
    py = StubAdapter("pyautogui")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py, logger=logger)
    with pytest.raises(DesktopControlNotFoundError):
        router.click(".*Notepad.*", "BotaoInexistente", allow_fallback=False)
    assert py.calls == []
    assert not any(record.getMessage() == FALLBACK_LOG_MESSAGE for record in records)


def test_router_falls_back_when_uia_unavailable_and_notify_uses_pyautogui() -> None:
    uia = StubAdapter(
        "uia",
        errors={
            "read_text": DesktopUnavailableError("sem pywinauto"),
            "open_app": DesktopWindowNotFoundError("janela ausente"),
        },
    )
    py = StubAdapter("pyautogui", control_text="texto do fallback")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py)

    read_result = router.read_text(".*Notepad.*")
    assert read_result["adapter"] == "pyautogui"
    assert read_result["value"] == "texto do fallback"

    open_result = router.open_app("notepad.exe", window_title=".*Notepad.*")
    assert open_result["adapter"] == "pyautogui"

    notify_result = router.notify("Concluido!")
    assert notify_result["adapter"] == "pyautogui"
    assert notify_result["message"] == "Concluido!"
    assert [call[0] for call in py.calls] == ["read_text", "open_app", "notify"]


def test_router_default_disabled_but_override_enables_fallback() -> None:
    uia = StubAdapter("uia", errors={"focus": DesktopWindowNotFoundError("sem janela")})
    py = StubAdapter("pyautogui")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py, default_allow_fallback=False)
    with pytest.raises(DesktopWindowNotFoundError):
        router.focus(".*Notepad.*")
    assert router.focus(".*Notepad.*", allow_fallback=True)["adapter"] == "pyautogui"


def test_router_list_controls_falls_back() -> None:
    uia = StubAdapter("uia", errors={"list_controls": DesktopControlNotFoundError("sem arvore")})
    py = StubAdapter("pyautogui")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py)
    result = router.list_controls(".*Notepad.*")
    assert result["adapter"] == "pyautogui"
    assert [call[0] for call in py.calls] == ["list_controls"]


# ---------------------------------------------------------------------------
# PyAutoGUI adapter (fallback cego)
# ---------------------------------------------------------------------------


class FakePyAutoGuiModule:
    def __init__(self) -> None:
        self.FAILSAFE = False
        self.PAUSE = 0.0
        self.alerts: list[tuple[Any, Any]] = []
        self.writes: list[tuple[str, float]] = []
        self.presses: list[str] = []
        self.hotkeys: list[tuple[str, ...]] = []
        self.clicks = 0

    def alert(self, *, text=None, title=None):  # type: ignore[no-untyped-def]
        self.alerts.append((title, text))

    def write(self, text, interval=0.0):  # type: ignore[no-untyped-def]
        self.writes.append((text, interval))

    def press(self, key):  # type: ignore[no-untyped-def]
        self.presses.append(key)

    def hotkey(self, *keys):  # type: ignore[no-untyped-def]
        self.hotkeys.append(tuple(keys))

    def click(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        self.clicks += 1


def test_pyautogui_adapter_enforces_failsafe_pause_and_alert(monkeypatch) -> None:
    fake = FakePyAutoGuiModule()
    monkeypatch.setitem(sys.modules, "pyautogui", fake)
    adapter = PyAutoGuiDesktopAdapter()
    result = adapter.notify("Automacao concluida")
    assert fake.FAILSAFE is True
    assert fake.PAUSE == 0.5
    assert fake.alerts == [("AutoPilotLab", "Automacao concluida")]
    assert result["adapter"] == "pyautogui"
    assert result["displayed"] is True

    # Mesmo se algo alterar os flags entre chamadas, o adapter reaplica.
    fake.FAILSAFE = False
    fake.PAUSE = 0.0
    adapter.hotkey("ctrl", "s")
    assert fake.FAILSAFE is True
    assert fake.PAUSE == 0.5
    assert fake.hotkeys == [("ctrl", "s")]


def test_pyautogui_adapter_type_text_lines_clear_and_click(monkeypatch) -> None:
    fake = FakePyAutoGuiModule()
    monkeypatch.setitem(sys.modules, "pyautogui", fake)
    adapter = PyAutoGuiDesktopAdapter()

    typed = adapter.type_text("", "linha1\nlinha2", pause=0.01)
    assert typed["chars"] == len("linha1\nlinha2")
    assert typed["fallback"] == "blind"
    assert [item[0] for item in fake.writes] == ["linha1", "linha2"]
    assert all(item[1] == 0.01 for item in fake.writes)
    assert fake.presses == ["enter"]

    fake.writes.clear()
    fake.presses.clear()
    adapter.type_text("", "abc", clear=True, pause=1.0)  # pause limitado a 0.5
    assert fake.hotkeys == [("ctrl", "a")]
    assert fake.presses == ["backspace"]
    assert fake.writes == [("abc", 0.5)]

    clicked = adapter.click("", "Botao")
    assert fake.clicks == 1
    assert clicked["fallback"] == "blind_click_at_cursor"


def test_pyautogui_adapter_read_text_is_unsupported(monkeypatch) -> None:
    fake = FakePyAutoGuiModule()
    monkeypatch.setitem(sys.modules, "pyautogui", fake)
    adapter = PyAutoGuiDesktopAdapter()
    with pytest.raises(DesktopFallbackUnsupportedError):
        adapter.read_text(".*Notepad.*")
    controls = adapter.list_controls(".*Notepad.*")
    assert controls["controls"] == []
    assert controls["adapter"] == "pyautogui"


def test_pyautogui_adapter_unavailable_when_import_fails(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "pyautogui", None)
    adapter = PyAutoGuiDesktopAdapter()
    with pytest.raises(DesktopUnavailableError):
        adapter.notify("oi")


def test_pyautogui_adapter_focus_via_pygetwindow(monkeypatch) -> None:
    fake_gui = FakePyAutoGuiModule()
    monkeypatch.setitem(sys.modules, "pyautogui", fake_gui)

    activated: list[str] = []

    class FakeWindow:
        def activate(self) -> None:
            activated.append("ok")

    class FakePyGetWindow:
        @staticmethod
        def getAllTitles() -> list[str]:
            return ["Documento - Sem titulo", "resumo.md - Bloco de Notas"]

        @staticmethod
        def getWindowsWithTitle(title: str) -> list[FakeWindow]:
            assert title == "resumo.md - Bloco de Notas"
            return [FakeWindow()]

    monkeypatch.setitem(sys.modules, "pygetwindow", FakePyGetWindow)
    adapter = PyAutoGuiDesktopAdapter()
    result = adapter.focus(".*(Notepad|Bloco de Notas).*")
    assert result["focused"] is True
    assert activated == ["ok"]

    with pytest.raises(DesktopWindowNotFoundError):
        adapter.focus(".*JanelaQueNaoExiste.*")


def test_pyautogui_adapter_focus_without_pygetwindow_is_best_effort(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "pyautogui", FakePyAutoGuiModule())
    monkeypatch.setitem(sys.modules, "pygetwindow", None)
    adapter = PyAutoGuiDesktopAdapter()
    result = adapter.focus(".*Notepad.*")
    assert result["focused"] is False
    assert "pygetwindow" in result["note"]


# ---------------------------------------------------------------------------
# UIA adapter (pywinauto) com fakes de arvore de controles
# ---------------------------------------------------------------------------


class FakeElementInfo:
    def __init__(self, name: str = "", control_type: str = "", automation_id: str = "", class_name: str = "") -> None:
        self.name = name
        self.control_type = control_type
        self.automation_id = automation_id
        self.class_name = class_name


class FakeControl:
    def __init__(self, info: FakeElementInfo, text: str = "") -> None:
        self.element_info = info
        self._text = text
        self.invoked = 0
        self.clicked = 0
        self.focused = 0
        self.typed: list[tuple[str, dict[str, Any]]] = []

    def invoke(self) -> None:
        self.invoked += 1

    def click_input(self) -> None:
        self.clicked += 1

    def set_focus(self) -> None:
        self.focused += 1

    def type_keys(self, keys: str, **kwargs: Any) -> None:
        self.typed.append((keys, kwargs))

    def window_text(self) -> str:
        return self._text


class FakeEditableControl(FakeControl):
    def __init__(self, info: FakeElementInfo, text: str = "", *, fail_set: bool = False) -> None:
        super().__init__(info, text=text)
        self.fail_set = fail_set
        self.set_values: list[str] = []

    def set_edit_text(self, text: str) -> None:
        if self.fail_set:
            raise RuntimeError("ValuePattern indisponivel")
        self.set_values.append(text)
        self._text = text


class FakeWindow:
    def __init__(self, descendants: list[FakeControl]) -> None:
        self._descendants = descendants
        self.focus_calls = 0

    def descendants(self) -> list[FakeControl]:
        return list(self._descendants)

    def set_focus(self) -> None:
        self.focus_calls += 1


def _uia_with_window(monkeypatch, window: FakeWindow) -> UiaDesktopAdapter:
    adapter = UiaDesktopAdapter(timeout=0.5)
    monkeypatch.setattr(adapter, "_connect", lambda title: (SimpleNamespace(), window))
    return adapter


def _notepad_controls() -> list[FakeControl]:
    return [
        FakeControl(FakeElementInfo(name="Arquivo", control_type="MenuItem")),
        FakeControl(FakeElementInfo(name="Salvar", control_type="Button", automation_id="btnSave")),
        FakeControl(FakeElementInfo(name="Cancelar", control_type="Button", automation_id="btnCancel")),
        FakeEditableControl(
            FakeElementInfo(name="Conteudo do documento", control_type="Edit", automation_id="TextEditor"),
            text="conteudo inicial",
        ),
        FakeControl(FakeElementInfo(name="Barra de status", control_type="StatusBar")),
    ]


def test_uia_list_controls_and_click_by_name_or_automation_id(monkeypatch) -> None:
    window = FakeWindow(_notepad_controls())
    adapter = _uia_with_window(monkeypatch, window)

    listed = adapter.list_controls(".*Notepad.*")
    assert listed["adapter"] == "uia"
    assert listed["count"] >= 4
    names = {item["name"] for item in listed["controls"]}
    assert {"Salvar", "Cancelar", "Conteudo do documento"} <= names

    save_button = window._descendants[1]
    cancel_button = window._descendants[2]
    by_name = adapter.click(".*Notepad.*", "Salvar")
    assert save_button.invoked == 1
    assert by_name["via"] == "invoke"
    assert by_name["control_name"] == "Salvar"

    by_id = adapter.click(".*Notepad.*", None, automation_id="btnCancel")
    assert cancel_button.invoked == 1
    assert by_id["automation_id"] == "btnCancel"

    with pytest.raises(DesktopControlNotFoundError):
        adapter.click(".*Notepad.*", "NaoExiste")


def test_uia_type_text_and_read_text_via_edit_control(monkeypatch) -> None:
    window = FakeWindow(_notepad_controls())
    adapter = _uia_with_window(monkeypatch, window)
    edit_control = window._descendants[3]

    typed = adapter.type_text(".*Notepad.*", "a+b{c}", pause=0.01)
    assert edit_control.focused == 1
    assert typed["via"] == "type_keys"
    assert typed["chars"] == len("a+b{c}")
    keys, kwargs = edit_control.typed[0]
    assert keys == "a{+}b{{}c{}}"  # caracteres especiais escapados para o parser do pywinauto
    assert kwargs["with_spaces"] is True
    assert kwargs["with_newlines"] is True

    read = adapter.read_text(".*Notepad.*")
    assert read["adapter"] == "uia"
    assert read["value"] == "conteudo inicial"
    assert read["chars"] == len("conteudo inicial")


def test_uia_type_text_clear_uses_set_edit_text_or_falls_back(monkeypatch) -> None:
    editable = FakeEditableControl(FakeElementInfo(name="Edit", control_type="Edit"), text="antigo")
    window = FakeWindow([editable])
    adapter = _uia_with_window(monkeypatch, window)
    result = adapter.type_text(".*App.*", "novo", control_name="Edit", clear=True)
    assert result["via"] == "set_edit_text"
    assert editable.set_values == ["novo"]

    failing = FakeEditableControl(FakeElementInfo(name="Edit", control_type="Edit"), text="antigo", fail_set=True)
    window2 = FakeWindow([failing])
    adapter2 = _uia_with_window(monkeypatch, window2)
    result2 = adapter2.type_text(".*App.*", "novo", control_name="Edit", clear=True)
    assert result2["via"] == "type_keys"
    assert failing.typed[0][0] == "^a{DELETE}"
    assert failing.typed[1][0] == "novo"


def test_uia_type_text_requires_editable_control(monkeypatch) -> None:
    window = FakeWindow([FakeControl(FakeElementInfo(name="Salvar", control_type="Button"))])
    adapter = _uia_with_window(monkeypatch, window)
    with pytest.raises(DesktopControlNotFoundError):
        adapter.type_text(".*App.*", "texto")
    with pytest.raises(DesktopControlNotFoundError):
        adapter.read_text(".*App.*")


def test_uia_open_app_builds_command_and_focuses_window(monkeypatch) -> None:
    recorded: list[tuple[str, bool]] = []
    started: list[dict[str, Any]] = []

    class FakeUiaApp:
        process = 4321

        def start(self, cmd_line: str, wait_for_idle: bool = True):
            recorded.append((cmd_line, wait_for_idle))
            return SimpleNamespace(process=4321)

    class FakeApplication:
        def __init__(self, *, backend: str) -> None:
            started.append({"backend": backend})

        def start(self, cmd_line: str, wait_for_idle: bool = True):  # pragma: no cover - usado via instancia
            return FakeUiaApp().start(cmd_line, wait_for_idle=wait_for_idle)

        @classmethod
        def __call__(cls, *, backend: str):  # pragma: no cover
            return cls(backend=backend)

    adapter = UiaDesktopAdapter(timeout=0.5)
    monkeypatch.setattr(adapter, "_load_application", lambda: FakeApplication)
    result = adapter.open_app("notepad.exe", path=Path("resumo.md"))
    assert started == [{"backend": "uia"}]
    assert recorded and recorded[0][1] is False
    assert "notepad.exe" in recorded[0][0]
    assert "resumo.md" in recorded[0][0]
    assert result["adapter"] == "uia"
    assert result["pid"] == 4321
    assert result["path"] == "resumo.md"
    assert result["started"] is True


def test_uia_open_app_reports_window_focus_failure_without_failing_open(monkeypatch) -> None:
    class FakeUiaApp:
        process = 99

        def start(self, cmd_line: str, wait_for_idle: bool = True):
            return SimpleNamespace(process=99)

    class FakeApplication:
        def __init__(self, *, backend: str) -> None:
            pass

        def start(self, cmd_line: str, wait_for_idle: bool = True):
            return FakeUiaApp().start(cmd_line, wait_for_idle=wait_for_idle)

    adapter = UiaDesktopAdapter(timeout=0.5)
    monkeypatch.setattr(adapter, "_load_application", lambda: FakeApplication)
    monkeypatch.setattr(adapter, "_connect", lambda title: (_ for _ in ()).throw(DesktopWindowNotFoundError("sem janela")))
    result = adapter.open_app("notepad.exe", window_title=".*Notepad.*")
    assert result["started"] is True
    assert result["focused"] is False


def test_uia_connection_errors_are_normalized(monkeypatch) -> None:
    adapter = UiaDesktopAdapter(timeout=0.5)
    with pytest.raises(DesktopWindowNotFoundError):
        adapter._connect("   ")
    with pytest.raises(DesktopError):
        adapter._connect("[regex-invalido")

    class BrokenApplication:
        def __init__(self, *, backend: str) -> None:
            raise RuntimeError("ElementNotFoundError simulado")

        def connect(self, **kwargs):  # pragma: no cover
            raise RuntimeError("nao deveria conectar")

    monkeypatch.setattr(adapter, "_load_application", lambda: BrokenApplication)
    with pytest.raises(DesktopWindowNotFoundError):
        adapter._connect(".*Notepad.*")


def test_uia_load_application_requires_windows_and_pywinauto(monkeypatch) -> None:
    adapter = UiaDesktopAdapter()
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(DesktopUnavailableError):
        adapter._load_application()
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setitem(sys.modules, "pywinauto", None)
    with pytest.raises(DesktopUnavailableError):
        adapter._load_application()


# ---------------------------------------------------------------------------
# DesktopTool (fachada) + acoes desktop_action
# ---------------------------------------------------------------------------


def test_desktop_tool_dispatches_all_desktop_actions() -> None:
    uia = StubAdapter("uia", control_text="conteudo lido")
    py = StubAdapter("pyautogui")
    tool = DesktopTool(router=DesktopRouter(uia_adapter=uia, pyautogui_adapter=py))

    read = tool.desktop_action("read_control", window_title=".*Notepad.*", allow_fallback=False)
    assert read["adapter"] == "uia"
    assert read["value"] == "conteudo lido"

    typed = tool.desktop_action(
        "type_text",
        window_title=".*Notepad.*",
        value="texto",
        clear=True,
        pause=0.1,
        allow_fallback=False,
    )
    assert typed["chars"] == len("texto")
    assert uia.calls[-1][0] == "type_text"
    assert uia.calls[-1][2]["clear"] is True
    assert uia.calls[-1][2]["pause"] == 0.1

    clicked = tool.desktop_action("click_control", window_title=".*Notepad.*", control_name="Salvar")
    assert clicked["control_name"] == "Salvar"

    opened = tool.desktop_action(
        "open_app",
        value="notepad.exe",
        path=Path("resumo.md"),
        display_path="demo_output/resumo.md",
        window_title=".*Notepad.*",
    )
    assert opened["app"] == "notepad.exe"
    assert opened["path"] == "demo_output/resumo.md"

    notified = tool.desktop_action("notify", value="Concluido!")
    assert notified["adapter"] == "pyautogui"
    assert [call[0] for call in py.calls] == ["notify"]


def test_desktop_tool_fallback_and_validation() -> None:
    logger, records = _capturing_logger("test.desktop_tool.fallback")
    uia = StubAdapter("uia", errors={"click": DesktopControlNotFoundError("controle ausente")})
    py = StubAdapter("pyautogui")
    router = DesktopRouter(uia_adapter=uia, pyautogui_adapter=py, logger=logger)
    tool = DesktopTool(router=router)

    result = tool.desktop_action("click_control", window_title=".*Notepad.*", control_name="Sumiu")
    assert result["adapter"] == "pyautogui"
    assert any(record.getMessage() == FALLBACK_LOG_MESSAGE for record in records)

    with pytest.raises(DesktopControlNotFoundError):
        tool.desktop_action(
            "click_control",
            window_title=".*Notepad.*",
            control_name="Sumiu",
            allow_fallback=False,
        )

    with pytest.raises(DesktopToolError):
        tool.desktop_action("open_app", value="  ")
    with pytest.raises(DesktopToolError):
        tool.desktop_action("click_control", window_title=".*Notepad.*")
    with pytest.raises(DesktopToolError):
        tool.desktop_action("click_control", control_name="Salvar")
    with pytest.raises(DesktopToolError):
        tool.desktop_action("type_text", value="abc")
    with pytest.raises(DesktopToolError):
        tool.desktop_action("read_control")
    with pytest.raises(DesktopToolError):
        tool.desktop_action("voar")


def test_desktop_tool_legacy_actions_use_router() -> None:
    uia = StubAdapter("uia")
    py = StubAdapter("pyautogui")
    tool = DesktopTool(router=DesktopRouter(uia_adapter=uia, pyautogui_adapter=py))
    legacy = tool.copy_paste_demo("texto legado", pause=0.2)
    assert legacy["action"] == "write_demo"
    assert legacy["chars"] == len("texto legado")
    assert legacy["pause"] == 0.5
    assert py.calls[-1][0] == "type_text"
    assert py.calls[-1][1][1] == "texto legado"

    opened = tool.notify_or_open(message="Concluido")
    assert opened["actions"] == ["alert"]
    assert py.calls[-1][0] == "notify"


# ---------------------------------------------------------------------------
# Executor + schema + demo comparativa
# ---------------------------------------------------------------------------


def test_executor_desktop_action_flow_with_bindings(tmp_path: Path) -> None:
    (tmp_path / "arquivo.txt").write_text("conteudo", encoding="utf-8")
    desktop = FakeDesktopTool(control_text="conteudo lido")
    plan = Plan.model_validate(
        {
            "goal": "Desktop action completo",
            "steps": [
                {
                    "id": "r",
                    "action": "desktop_action",
                    "desktop_action": "read_control",
                    "window_title": ".*Notepad.*",
                    "allow_fallback": False,
                },
                {
                    "action": "desktop_action",
                    "desktop_action": "type_text",
                    "window_title": ".*Notepad.*",
                    "value": "lido={{r.chars}}",
                    "clear": True,
                    "pause": 0.1,
                },
                {
                    "action": "desktop_action",
                    "desktop_action": "click_control",
                    "window_title": ".*Notepad.*",
                    "control_name": "Salvar",
                },
                {
                    "action": "desktop_action",
                    "desktop_action": "open_app",
                    "value": "notepad.exe",
                    "path": "arquivo.txt",
                    "window_title": ".*Notepad.*",
                },
                {
                    "action": "desktop_action",
                    "desktop_action": "notify",
                    "value": "fim {{r.chars}}",
                },
            ],
        }
    )
    report = Executor(_settings(tmp_path), desktop_tool=desktop).execute(plan)
    assert report.status == "success"
    assert [step.status.value for step in report.steps] == ["success"] * 5
    read_record, type_record, click_record, open_record, notify_record = desktop.actions
    assert read_record["allow_fallback"] is False
    assert type_record["value"] == "lido=13"
    assert type_record["clear"] is True
    assert type_record["pause"] == 0.1
    assert click_record["control_name"] == "Salvar"
    assert open_record["path"] == "arquivo.txt"
    assert open_record["value"] == "notepad.exe"
    assert notify_record["value"] == "fim 13"
    assert desktop.typed[0]["text"] == "lido=13"


def test_executor_desktop_action_dry_run_is_side_effect_free(tmp_path: Path) -> None:
    desktop = FakeDesktopTool()
    plan = Plan.model_validate(
        {
            "goal": "Dry-run desktop",
            "steps": [
                {
                    "action": "desktop_action",
                    "desktop_action": "open_app",
                    "value": "notepad.exe",
                    "path": "demo_output/resumo.md",
                    "window_title": ".*Notepad.*",
                },
                {
                    "action": "desktop_action",
                    "desktop_action": "notify",
                    "value": "fim",
                    "allow_fallback": False,
                },
            ],
        }
    )
    report = Executor(
        Settings(workspace_dir=tmp_path, llm_api_key=None, desktop_allow_fallback=False),
        desktop_tool=desktop,
        dry_run=True,
    ).execute(plan)
    assert report.status == "dry_run"
    assert all(step.status.value == "planned" for step in report.steps)
    assert desktop.actions == []
    first = report.steps[0].result
    assert first["desktop_action"] == "open_app"
    assert first["allow_fallback"] is False
    assert first["path"] == "demo_output/resumo.md"
    assert first["has_value"] is True
    assert report.steps[1].result["allow_fallback"] is False


def test_training_demo_plan_matches_example_and_uses_required_actions() -> None:
    generated = build_training_demo_plan()
    example_data = json.loads((ROOT / "examples" / "training_demo.json").read_text(encoding="utf-8"))
    example_plan = Plan.model_validate(example_data)
    assert generated.model_dump(mode="json") == example_plan.model_dump(mode="json")
    actions = {step.action for step in generated.steps}
    assert ActionType.DESKTOP_ACTION in actions
    subactions = {step.desktop_action for step in generated.steps if step.action == ActionType.DESKTOP_ACTION}
    assert subactions == {
        DesktopAction.OPEN_APP,
        DesktopAction.READ_CONTROL,
        DesktopAction.TYPE_TEXT,
        DesktopAction.NOTIFY,
    }
    assert generated.steps[-1].desktop_action == DesktopAction.NOTIFY


def test_training_demo_end_to_end_with_fakes(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "notas.txt").write_text("https://example.com\nhttps://python.org\n", encoding="utf-8")
    ExcelAdapter().write(
        tmp_path / "data" / "links.xlsx",
        display_path="data/links.xlsx",
        mode="overwrite",
        sheet="Links",
        value=[["URLs", "Titulo"], ["https://example.com", ""], ["https://python.org", ""]],
    )
    web = FakeWebTool({"https://example.com": "Example Domain", "https://python.org": "Python"})
    desktop = FakeDesktopTool(control_text="conteudo do resumo")
    plan = build_training_demo_plan()
    report = Executor(_settings(tmp_path), web_tool=web, desktop_tool=desktop).execute(plan)
    assert report.status == "success", report.model_dump()
    assert [step.status.value for step in report.steps] == ["success"] * len(plan.steps)

    markdown = (tmp_path / "demo_output" / "resumo.md").read_text(encoding="utf-8")
    assert "- [Example Domain](https://example.com)" in markdown
    assert "- [Python](https://python.org)" in markdown

    result_xlsx = tmp_path / "demo_output" / "links_resultado.xlsx"
    adapter = ExcelAdapter()
    assert adapter.read(result_xlsx, display_path="links.xlsx", sheet="Links", column="A", start_row=2).values == [
        "https://example.com",
        "https://python.org",
    ]
    assert adapter.read(result_xlsx, display_path="links.xlsx", sheet="Links", column="B", start_row=2).values == [
        "Example Domain",
        "Python",
    ]

    actions = desktop.actions
    assert [item["action"] for item in actions] == ["open_app", "read_control", "type_text", "notify"]
    assert actions[0]["path"] == "demo_output/resumo.md"
    assert actions[0]["value"] == "notepad.exe"
    assert actions[2]["value"].endswith("[AutoPilotLab] Digitado via UIA")
    assert actions[3]["value"] == "Automacao concluida! UIA leu 18 caracteres do Notepad."
