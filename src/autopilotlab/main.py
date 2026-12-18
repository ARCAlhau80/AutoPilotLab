"""API FastAPI do AutoPilotLab."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import __version__
from .config import Settings
from .logging_config import configure_logging, get_logger
from .paths import safe_error_message
from .planner import PlannerConfigError, PlannerError, PlanValidationError
from .schemas import ExecuteRequest, ExecutionReport, Plan, PlanRequest
from .service import AutoPilotService


def create_app(settings: Settings | None = None, *, service: AutoPilotService | None = None) -> FastAPI:
    app_settings = settings or (service.settings if service else Settings.from_env())
    configure_logging(app_settings.log_level, workspace=app_settings.workspace_dir)
    logger = get_logger("autopilotlab.api")
    app = FastAPI(
        title="AutoPilotLab",
        version=__version__,
        description=(
            "Ferramenta educacional de automacao RPA hibrida: documentos multi-formato, "
            "Playwright, PyAutoGUI e planejamento por LLM OpenAI-compatible."
        ),
    )
    app.state.service = service or AutoPilotService(app_settings)

    def _service() -> AutoPilotService:
        return app.state.service

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {"loc": list(err.get("loc", [])), "msg": err.get("msg", "invalido")}
            for err in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": "Requisicao invalida.", "errors": errors})

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Requisicao invalida."
        return JSONResponse(status_code=exc.status_code, content={"detail": detail})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_error", extra={"event": "unhandled_error", "error_type": type(exc).__name__})
        return JSONResponse(status_code=500, content={"detail": "Erro interno ao processar a solicitacao."})

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "service": "AutoPilotLab", "version": __version__}

    @app.post("/plan", response_model=Plan)
    def plan(request: PlanRequest) -> Plan:
        try:
            return _service().plan(request.instruction)
        except PlanValidationError as exc:
            raise HTTPException(status_code=422, detail=safe_error_message(exc, app_settings.workspace_dir)) from exc
        except PlannerConfigError as exc:
            raise HTTPException(status_code=400, detail=safe_error_message(exc, app_settings.workspace_dir)) from exc
        except PlannerError as exc:
            raise HTTPException(status_code=502, detail=safe_error_message(exc, app_settings.workspace_dir)) from exc

    def _execute(request: ExecuteRequest) -> ExecutionReport:
        service = _service()
        plan_data = request.plan
        if plan_data is None:
            try:
                plan_data = service.plan(request.instruction or "")
            except PlanValidationError as exc:
                raise HTTPException(status_code=422, detail=safe_error_message(exc, app_settings.workspace_dir)) from exc
            except PlannerConfigError as exc:
                raise HTTPException(status_code=400, detail=safe_error_message(exc, app_settings.workspace_dir)) from exc
            except PlannerError as exc:
                raise HTTPException(status_code=502, detail=safe_error_message(exc, app_settings.workspace_dir)) from exc
        return service.execute(plan_data, dry_run=request.dry_run)

    @app.post("/execute", response_model=ExecutionReport)
    def execute(request: ExecuteRequest) -> ExecutionReport:
        return _execute(request)

    @app.post("/process", response_model=ExecutionReport)
    def process(request: ExecuteRequest) -> ExecutionReport:
        """Alias de compatibilidade para /execute."""
        return _execute(request)

    return app


app = create_app()
