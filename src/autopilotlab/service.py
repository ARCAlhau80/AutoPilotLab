"""Camada de servico: orquestra planner + executor com dependencias injetaveis."""

from __future__ import annotations

from .config import Settings
from .executor import Executor
from .logging_config import configure_logging
from .planner import LLMPlanner
from .schemas import ExecutionReport, Plan
from .tools.desktop_tool import DesktopTool
from .tools.docs import DocumentRegistry, default_registry
from .tools.web_tool import WebTool


class AutoPilotService:
    """Fachada da aplicacao para CLI e API."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        planner: LLMPlanner | None = None,
        registry: DocumentRegistry | None = None,
        web_tool: WebTool | None = None,
        desktop_tool: DesktopTool | None = None,
    ) -> None:
        self.settings = settings or Settings.from_env()
        configure_logging(self.settings.log_level, workspace=self.settings.workspace_dir)
        self.registry = registry or default_registry
        self.web_tool = web_tool
        self.desktop_tool = desktop_tool
        self.planner = planner or LLMPlanner(self.settings)

    def plan(self, instruction: str) -> Plan:
        return self.planner.generate_plan(instruction)

    def execute(self, plan: Plan, *, dry_run: bool = False) -> ExecutionReport:
        executor = Executor(
            self.settings,
            registry=self.registry,
            web_tool=self.web_tool,
            desktop_tool=self.desktop_tool,
            dry_run=dry_run,
        )
        return executor.execute(plan)

    def run(self, instruction: str, *, dry_run: bool = False) -> ExecutionReport:
        plan = self.plan(instruction)
        return self.execute(plan, dry_run=dry_run)
