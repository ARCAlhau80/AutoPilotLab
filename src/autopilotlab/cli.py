"""CLI do AutoPilotLab (plan / execute / run / serve)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .config import Settings
from .executor import ExecutorError
from .formatter import format_plan, format_report
from .logging_config import get_logger
from .offline_planner import build_training_demo_plan
from .paths import safe_error_message
from .planner import PlannerConfigError, PlannerError, PlanValidationError
from .schemas import Plan
from .service import AutoPilotService
from .tools.docs import DocumentAdapterError
from .tools.web_tool import WebToolError


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autopilotlab",
        description=(
            "Automacao RPA hibrida educacional "
            "(docs + Playwright + escada desktop UIA/PyAutoGUI + LLM opcional)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan_cmd = subparsers.add_parser("plan", help="Gera plano JSON a partir de instrucao natural.")
    plan_cmd.add_argument("instruction", nargs="+", help="Instrucao em linguagem natural.")
    plan_cmd.add_argument("--workspace", default=None, help="Diretorio workspace (default: cwd/.env).")
    plan_cmd.add_argument("--out", default=None, help="Grava o plano JSON neste arquivo.")
    plan_cmd.add_argument("--json", action="store_true", dest="as_json")

    execute_cmd = subparsers.add_parser("execute", help="Executa um plano JSON salvo em arquivo.")
    execute_cmd.add_argument("plan_file", help="Arquivo JSON do plano.")
    execute_cmd.add_argument("--workspace", default=None)
    execute_cmd.add_argument("--dry-run", action="store_true")
    execute_cmd.add_argument("--json", action="store_true", dest="as_json")

    run_cmd = subparsers.add_parser("run", help="Gera plano (ou usa --plan-file) e executa.")
    run_cmd.add_argument("instruction", nargs="?", default=None)
    run_cmd.add_argument("--plan-file", default=None)
    run_cmd.add_argument("--workspace", default=None)
    run_cmd.add_argument("--dry-run", action="store_true")
    run_cmd.add_argument("--json", action="store_true", dest="as_json")

    serve_cmd = subparsers.add_parser("serve", help="Sobe a API FastAPI (uvicorn).")
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8000)
    serve_cmd.add_argument("--workspace", default=None)

    agent_cmd = subparsers.add_parser(
        "agent",
        help="Executa o AutoPilot para um diretorio alvo (atalho: autopilotlab @src/autopilotlab\\).",
    )
    agent_cmd.add_argument("target", help="Diretorio alvo no formato @caminho (ou caminho simples).")
    agent_cmd.add_argument(
        "instruction",
        nargs="*",
        help="Instrucao opcional (default: demo comparativa de treinamento).",
    )
    agent_cmd.add_argument("--plan-file", default=None, help="Executa um plano JSON em vez da demo.")
    agent_cmd.add_argument("--workspace", default=None)
    agent_cmd.add_argument("--dry-run", action="store_true")
    agent_cmd.add_argument("--json", action="store_true", dest="as_json")
    return parser


def _resolve_agent_target(raw_target: str, workspace: Path) -> str:
    cleaned = (raw_target or "").strip()
    if cleaned.startswith("@"):
        cleaned = cleaned[1:]
    cleaned = cleaned.strip().strip('"').strip("'")
    while len(cleaned) > 1 and cleaned[-1] in ("\\", "/") and cleaned[-2] != ":":
        cleaned = cleaned[:-1]
    if not cleaned:
        raise ValueError("Informe o diretorio alvo no formato @caminho.")

    root = workspace.resolve()
    candidate = Path(cleaned)
    is_relative = not candidate.is_absolute()
    if is_relative:
        candidate = root / candidate
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise ValueError("Diretorio alvo invalido.") from exc
    if not resolved.is_dir():
        raise ValueError("Diretorio alvo nao encontrado.")
    try:
        relative = resolved.relative_to(root)
    except ValueError:
        if is_relative:
            raise ValueError("Diretorio alvo fora do workspace nao e permitido.") from None
        return resolved.name
    return relative.as_posix() or "."


def _load_plan_file(raw_path: str) -> Plan:
    path = Path(raw_path)
    if not path.is_file():
        raise PlanValidationError("Arquivo de plano nao encontrado.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PlanValidationError("Arquivo de plano JSON invalido.") from exc
    return Plan.model_validate(data)


def _print_json(payload: object) -> None:
    if hasattr(payload, "model_dump"):
        data = payload.model_dump(mode="json")  # type: ignore[union-attr]
    else:
        data = payload
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main(argv: Sequence[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    # Atalho de agente: `autopilotlab @src/autopilotlab\` equivale a `agent @src/autopilotlab\`.
    if raw_argv and raw_argv[0].startswith("@") and len(raw_argv[0]) > 1:
        raw_argv = ["agent", *raw_argv]
    parser = _build_parser()
    args = parser.parse_args(raw_argv)

    try:
        if args.command == "serve":
            import uvicorn  # type: ignore

            from .main import create_app

            settings = Settings.from_env(args.workspace)
            app = create_app(settings)
            uvicorn.run(app, host=args.host, port=args.port, log_level="info")
            return 0

        settings = Settings.from_env(args.workspace)
        service = AutoPilotService(settings)

        if args.command == "agent":
            target_label = _resolve_agent_target(args.target, settings.workspace_dir)
            if args.plan_file:
                plan = _load_plan_file(args.plan_file)
            elif args.instruction:
                plan = service.plan(" ".join(args.instruction))
            else:
                plan = build_training_demo_plan()
            get_logger("autopilotlab.cli").info(
                "agent_target",
                extra={"event": "agent_target", "target": target_label},
            )
            report = service.execute(plan, dry_run=args.dry_run)
            _output_report(report, args.as_json)
            return 0 if report.status in ("success", "dry_run") else 1

        if args.command == "plan":
            instruction = " ".join(args.instruction)
            plan = service.plan(instruction)
            if args.out:
                out_path = Path(args.out)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(plan.model_dump_json(indent=2) + "\n", encoding="utf-8")
                print(f"Plano salvo em {out_path.name}", file=sys.stderr)
            if getattr(args, "as_json", False):
                _print_json(plan)
            else:
                print(format_plan(plan))
            return 0

        if args.command == "execute":
            plan = _load_plan_file(args.plan_file)
            report = service.execute(plan, dry_run=args.dry_run)
            _output_report(report, args.as_json)
            return 0 if report.status in ("success", "dry_run") else 1

        if args.command == "run":
            if args.plan_file:
                plan = _load_plan_file(args.plan_file)
            elif args.instruction:
                plan = service.plan(args.instruction)
            else:
                parser.error("run exige instruction ou --plan-file")
            report = service.execute(plan, dry_run=args.dry_run)
            _output_report(report, args.as_json)
            return 0 if report.status in ("success", "dry_run") else 1

    except (PlanValidationError, PlannerConfigError, PlannerError) as exc:
        print(f"Erro de planejamento: {safe_error_message(exc)}", file=sys.stderr)
        return 1
    except (DocumentAdapterError, WebToolError, ExecutorError, ValueError) as exc:
        print(f"Erro de execucao: {safe_error_message(exc)}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - nao expor stack trace ao usuario
        print(f"Erro inesperado: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


def _output_report(report, as_json: bool) -> None:  # type: ignore[no-untyped-def]
    if as_json:
        _print_json(report)
    else:
        print(format_report(report))


def cli() -> None:
    raise SystemExit(main())


if __name__ == "__main__":
    cli()
