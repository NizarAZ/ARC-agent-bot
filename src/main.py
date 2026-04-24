from __future__ import annotations

import argparse
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from src.config_loader import ConfigPaths, default_config_paths, load_configs, validate_profiles
from src.env_loader import load_dotenv
from src.execution.action_executor import ActionExecutor
from src.logging.activity_logger import get_logger
from src.logging.tx_journal import TxJournal
from src.reporting.export_csv import export_action_counts, export_profile_counts, export_strategy_counts
from src.reporting.weekly_report import build_summary
from src.safety.pause_rules import should_pause
from src.safety.preflight_checks import run_preflight
from src.scheduler.session_scheduler import SessionScheduler
from src.scheduler.weekly_plan import update_action_last_run
from src.state.checkpoints import CheckpointStore
from src.state.session_store import SessionStore
from src.tasks.bridge_in import run as run_bridge
from src.tasks.claim_faucet import run as run_faucet
from src.tasks.deploy_contract import run as run_deploy
from src.tasks.interact_contract import run as run_interact
from src.tasks.mint_nft import run as run_mint_nft
from src.tasks.provide_liquidity import run as run_lp
from src.tasks.send_gm import run as run_send_gm
from src.tasks.swap_stables import run as run_swap
from src.tasks.wallet_transfer import run as run_transfer

TASK_MAP = {
    "claim_faucet": run_faucet,
    "bridge_in": run_bridge,
    "swap_stables": run_swap,
    "provide_liquidity": run_lp,
    "wallet_transfer": run_transfer,
    "send_gm": run_send_gm,
    "mint_nft": run_mint_nft,
    "deploy_contract": run_deploy,
    "interact_contract": run_interact,
}



def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Arc farming bot")

    # Legacy root flags for backward compatibility.
    parser.add_argument("--dry-run", action="store_true", dest="legacy_dry_run")
    parser.add_argument("--strategy", dest="legacy_strategy_path")
    parser.add_argument("--risk", dest="legacy_risk_path")

    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="execute one farming session")
    run_parser.add_argument("--dry-run", action="store_true")
    run_parser.add_argument("--network", default="arc_testnet")
    run_parser.add_argument("--profile")
    run_parser.add_argument("--strategy")
    run_parser.add_argument("--networks-config", default="config/networks.yaml")
    run_parser.add_argument("--profiles-config", default="config/profiles.yaml")
    run_parser.add_argument("--strategies-config", default="config/strategies.yaml")
    run_parser.add_argument("--actions-config", default="config/actions.yaml")
    run_parser.add_argument("--risk-config", default="config/risk_limits.yaml")

    status_parser = subparsers.add_parser("status", help="show runtime status")
    status_parser.add_argument("--network", default="arc_testnet")
    status_parser.add_argument("--networks-config", default="config/networks.yaml")
    status_parser.add_argument("--profiles-config", default="config/profiles.yaml")
    status_parser.add_argument("--strategies-config", default="config/strategies.yaml")
    status_parser.add_argument("--actions-config", default="config/actions.yaml")
    status_parser.add_argument("--risk-config", default="config/risk_limits.yaml")

    report_parser = subparsers.add_parser("report", help="build session report")
    report_parser.add_argument("--period", choices=["daily", "weekly"], default="weekly")
    report_parser.add_argument("--sessions-dir", default="data/sessions")
    report_parser.add_argument("--export-csv", default="")

    profiles_parser = subparsers.add_parser("profiles", help="profile operations")
    profiles_parser.add_argument("operation", choices=["list", "validate"], nargs="?", default="list")
    profiles_parser.add_argument("--profiles-config", default="config/profiles.yaml")
    profiles_parser.add_argument("--networks-config", default="config/networks.yaml")
    profiles_parser.add_argument("--strategies-config", default="config/strategies.yaml")
    profiles_parser.add_argument("--actions-config", default="config/actions.yaml")
    profiles_parser.add_argument("--risk-config", default="config/risk_limits.yaml")

    strategies_parser = subparsers.add_parser("strategies", help="strategy operations")
    strategies_parser.add_argument("operation", choices=["list", "show"], nargs="?", default="list")
    strategies_parser.add_argument("--name")
    strategies_parser.add_argument("--networks-config", default="config/networks.yaml")
    strategies_parser.add_argument("--profiles-config", default="config/profiles.yaml")
    strategies_parser.add_argument("--strategies-config", default="config/strategies.yaml")
    strategies_parser.add_argument("--actions-config", default="config/actions.yaml")
    strategies_parser.add_argument("--risk-config", default="config/risk_limits.yaml")

    args = parser.parse_args(argv)

    if args.command is None:
        args.command = "run"
        args.dry_run = bool(args.legacy_dry_run)
        args.network = "arc_testnet"
        args.profile = None
        args.strategy = None
        args.networks_config = "config/networks.yaml"
        args.profiles_config = "config/profiles.yaml"
        args.actions_config = "config/actions.yaml"
        args.strategies_config = args.legacy_strategy_path or "config/strategies.yaml"
        args.risk_config = args.legacy_risk_path or "config/risk_limits.yaml"

    return args



def _config_paths_from_args(args: argparse.Namespace) -> ConfigPaths:
    defaults = default_config_paths()
    return ConfigPaths(
        networks=Path(getattr(args, "networks_config", defaults.networks)),
        profiles=Path(getattr(args, "profiles_config", defaults.profiles)),
        strategies=Path(getattr(args, "strategies_config", defaults.strategies)),
        actions=Path(getattr(args, "actions_config", defaults.actions)),
        risk=Path(getattr(args, "risk_config", defaults.risk)),
    )



def _network_or_error(bundle: dict, name: str) -> dict:
    networks = bundle.get("networks", {})
    network = networks.get(name)
    if not network:
        raise ValueError(f"Unknown network '{name}'")
    return network



def _enforce_testnet_guard(risk_cfg: dict, network_name: str, network: dict) -> list[str]:
    enforce = risk_cfg.get("risk_limits", {}).get("enforce_testnet_only", True)
    if not enforce:
        return []

    text = f"{network_name} {network.get('name', '')}".lower()
    if "testnet" not in text:
        return ["risk_limits.enforce_testnet_only is true, but selected network does not look like testnet"]
    return []


def _should_stop_after_failure(stop_on_error: bool, allow_failure: bool) -> bool:
    return bool(stop_on_error and not allow_failure)



def command_run(args: argparse.Namespace) -> int:
    logger = get_logger("arc-bot")
    paths = _config_paths_from_args(args)
    checkpoint_store = CheckpointStore(Path("data/checkpoints.json"))
    session_store = SessionStore(Path("data/sessions"))
    tx_journal = TxJournal(Path("data/tx_history/journal.jsonl"))

    bundle = load_configs(paths)
    preflight = run_preflight(paths, bundle)
    if not preflight["ok"]:
        logger.error("Preflight failed: %s", "; ".join(preflight.get("errors", [])))
        return 1

    risk_limits = bundle.get("risk", {}).get("risk_limits", {})
    max_daily_sessions = int(risk_limits.get("max_daily_sessions", 0))
    min_seconds_between_txs = float(risk_limits.get("min_seconds_between_txs", 0))

    today = datetime.now(timezone.utc).date().isoformat()
    session_date = checkpoint_store.get("session_date")
    daily_session_count = int(checkpoint_store.get("daily_session_count", 0))

    if session_date != today:
        checkpoint_store.set("session_date", today)
        checkpoint_store.set("daily_session_count", 0)
        checkpoint_store.save()
        session_date = today
        daily_session_count = 0

    if max_daily_sessions > 0 and session_date == today and daily_session_count >= max_daily_sessions:
        logger.warning(
            "Daily session cap reached for %s (%s/%s). Exiting.",
            today,
            daily_session_count,
            max_daily_sessions,
        )
        checkpoint_store.save()
        return 0

    network = _network_or_error(bundle, args.network)
    guard_errors = _enforce_testnet_guard(bundle.get("risk", {}), args.network, network)
    if guard_errors:
        logger.error("Guard failed: %s", "; ".join(guard_errors))
        return 1

    if should_pause(paths.risk):
        logger.warning("Pause rule triggered; exiting without running tasks.")
        return 0

    scheduler = SessionScheduler(bundle, checkpoint_store)
    plan = scheduler.build_session(
        network_name=args.network,
        requested_profile=args.profile,
        requested_strategy=args.strategy,
    )

    action_executor = ActionExecutor(bundle["actions"], network, dry_run=args.dry_run)
    stop_on_error = bundle.get("risk", {}).get("risk_limits", {}).get("stop_on_error", False)
    actions_cfg = bundle.get("actions", {}).get("actions", {})
    strategy_jitter = plan["strategy"].get("delay_jitter_seconds", [0, 0])
    if isinstance(strategy_jitter, list) and len(strategy_jitter) == 2:
        jitter_min = float(strategy_jitter[0])
        jitter_max = float(strategy_jitter[1])
    else:
        jitter_min = 0.0
        jitter_max = 0.0
    if jitter_max < jitter_min:
        jitter_min, jitter_max = jitter_max, jitter_min

    logger.info(
        "Session plan profile=%s strategy=%s actions=%s",
        plan["profile"].get("name"),
        plan["strategy_name"],
        ", ".join(plan["actions"]),
    )

    session_result = {
        "timestamp": plan["timestamp"],
        "dry_run": args.dry_run,
        "profile": plan["profile"].get("name"),
        "strategy": plan["strategy_name"],
        "network": args.network,
        "actions": [],
    }

    successful_actions: list[str] = []
    for idx, action_name in enumerate(plan["actions"]):
        action_cfg = actions_cfg.get(action_name, {})
        allow_failure = bool(action_cfg.get("allow_failure", False))
        runner = TASK_MAP.get(action_name)
        if runner is None:
            result = {
                "action": action_name,
                "ok": False,
                "status": "error",
                "error_code": "unknown_action",
                "tx_hash": None,
                "tx": {},
                "profile": plan["profile"].get("name"),
                "strategy": plan["strategy_name"],
                "network": network.get("name"),
            }
        else:
            result = runner(
                {
                    "dry_run": args.dry_run,
                    "checkpoints": checkpoint_store,
                    "logger": logger,
                    "profile": plan["profile"],
                    "strategy_name": plan["strategy_name"],
                    "strategy": plan["strategy"],
                    "network": network,
                    "action_executor": action_executor,
                }
            )

        session_result["actions"].append(result)
        if result.get("ok"):
            successful_actions.append(action_name)
        if result.get("tx_hash"):
            tx_journal.append(result)

        if not result.get("ok") and _should_stop_after_failure(stop_on_error, allow_failure):
            logger.warning("Stopping session due to stop_on_error after action %s", action_name)
            break

        if not result.get("ok") and allow_failure:
            logger.warning(
                "Action %s failed but is marked allow_failure=true; continuing.",
                action_name,
            )

        if idx < len(plan["actions"]) - 1:
            action_jitter = action_cfg.get("delay_after_seconds")
            if isinstance(action_jitter, list) and len(action_jitter) == 2:
                action_jitter_min = float(action_jitter[0])
                action_jitter_max = float(action_jitter[1])
                if action_jitter_max < action_jitter_min:
                    action_jitter_min, action_jitter_max = action_jitter_max, action_jitter_min
                jitter_seconds = random.uniform(action_jitter_min, action_jitter_max)
                jitter_source = "action_override"
            else:
                jitter_seconds = random.uniform(jitter_min, jitter_max)
                jitter_source = "strategy"

            total_delay = min_seconds_between_txs + jitter_seconds
            if total_delay > 0:
                logger.info(
                    "Sleeping %.2f seconds before next action (base=%.2f, jitter=%.2f, source=%s)",
                    total_delay,
                    min_seconds_between_txs,
                    jitter_seconds,
                    jitter_source,
                )
                time.sleep(total_delay)

    update_action_last_run(checkpoint_store, successful_actions, plan["timestamp"])
    checkpoint_store.set("last_session", plan["timestamp"])
    checkpoint_store.set("session_date", today)
    checkpoint_store.set("daily_session_count", int(checkpoint_store.get("daily_session_count", 0)) + 1)
    checkpoint_store.save()
    session_store.write(session_result)

    logger.info("Session complete: %s actions", len(session_result["actions"]))
    return 0



def command_status(args: argparse.Namespace) -> int:
    paths = _config_paths_from_args(args)
    checkpoint_store = CheckpointStore(Path("data/checkpoints.json"))

    bundle = load_configs(paths)
    preflight = run_preflight(paths, bundle)

    status = {
        "ok": preflight["ok"],
        "profile_cursor": checkpoint_store.get("profile_cursor", 0),
        "last_session": checkpoint_store.get("last_session"),
        "errors": preflight.get("errors", []),
    }
    print(json.dumps(status, indent=2))
    return 0 if preflight["ok"] else 1



def command_report(args: argparse.Namespace) -> int:
    since_days = 1 if args.period == "daily" else 7
    summary = build_summary(Path(args.sessions_dir), since_days=since_days)
    print(json.dumps(summary, indent=2))

    if args.export_csv:
        export_base = Path(args.export_csv)
        export_action_counts(summary, export_base.with_name("action_counts.csv"))
        export_profile_counts(summary, export_base.with_name("profile_counts.csv"))
        export_strategy_counts(summary, export_base.with_name("strategy_counts.csv"))

    return 0



def command_profiles(args: argparse.Namespace) -> int:
    paths = _config_paths_from_args(args)
    bundle = load_configs(paths)

    if args.operation == "validate":
        errors = validate_profiles(bundle.get("profiles", {}))
        result = {"ok": not errors, "errors": errors}
        print(json.dumps(result, indent=2))
        return 0 if not errors else 1

    profiles = bundle.get("profiles", {}).get("profiles", [])
    rows = [
        {
            "name": p.get("name"),
            "enabled": p.get("enabled", True),
            "networks": p.get("networks", []),
            "strategies": p.get("strategies", []),
        }
        for p in profiles
    ]
    print(json.dumps(rows, indent=2))
    return 0



def command_strategies(args: argparse.Namespace) -> int:
    paths = _config_paths_from_args(args)
    bundle = load_configs(paths)
    strategies = bundle.get("strategies", {}).get("strategies", {})

    if args.operation == "show":
        if not args.name:
            print(json.dumps({"ok": False, "error": "--name is required for show"}, indent=2))
            return 1
        strategy = strategies.get(args.name)
        if not strategy:
            print(json.dumps({"ok": False, "error": f"strategy '{args.name}' not found"}, indent=2))
            return 1
        print(json.dumps({args.name: strategy}, indent=2))
        return 0

    print(json.dumps(sorted(strategies.keys()), indent=2))
    return 0



def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = parse_args(argv)
    if args.command == "run":
        return command_run(args)
    if args.command == "status":
        return command_status(args)
    if args.command == "report":
        return command_report(args)
    if args.command == "profiles":
        return command_profiles(args)
    if args.command == "strategies":
        return command_strategies(args)
    raise ValueError(f"Unsupported command '{args.command}'")


if __name__ == "__main__":
    raise SystemExit(main())
