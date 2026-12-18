"""Camada de servico: orquestra planner + executor com dependencias injetaveis."""

from __future__ import annotations

from .config import Settings
from .executor import Executor
from .logging_config import configure_logging, get_logger
from .offline_planner import plan_from_instruction
from .planner import LLMPlanner, PlannerUnavailableError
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
        self.logger = get_logger("autopilotlab.service")

    def plan(self, instruction: str) -> Plan:
        try:
            return self.planner.generate_plan(instruction)
        except PlannerUnavailableError as exc:
            # Ollama local e opcional: se o provedor nao responder, tenta plano offline conhecido.
            if not self.settings.llm_optional:
                raise
            offline_plan = plan_from_instruction(instruction)
            if offline_plan is None:
                raise PlannerUnavailableError(
                    "LLM/Ollama local indisponivel e nao ha plano offline para esta instrucao. "
                    "Inicie o Ollama ou informe um plano com --plan-file."
                ) from exc
            self.logger.warning(
                "llm_indisponivel_usando_plano_offline",
                extra={"event": "llm_indisponivel_usando_plano_offline", "planner": "offline"},
            )
            return offline_plan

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
