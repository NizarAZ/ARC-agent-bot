from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class ConfigPaths:
    networks: Path
    profiles: Path
    strategies: Path
    actions: Path
    risk: Path



def default_config_paths() -> ConfigPaths:
    return ConfigPaths(
        networks=Path("config/networks.yaml"),
        profiles=Path("config/profiles.yaml"),
        strategies=Path("config/strategies.yaml"),
        actions=Path("config/actions.yaml"),
        risk=Path("config/risk_limits.yaml"),
    )



def load_yaml_file(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}



def _resolve_env_string(value: str) -> str:
    if value.startswith("${") and value.endswith("}"):
        key = value[2:-1].strip()
        return os.getenv(key, "")
    return value



def _resolve_env_values(obj):
    if isinstance(obj, dict):
        return {k: _resolve_env_values(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_env_values(v) for v in obj]
    if isinstance(obj, str):
        return _resolve_env_string(obj)
    return obj



def _normalize_legacy_strategies(raw: dict) -> dict:
    if "strategies" in raw:
        return raw

    legacy = raw.get("strategy")
    if not legacy:
        return {"strategies": {}}

    return {
        "strategies": {
            "default": {
                "weight": 1,
                "actions_per_session": {
                    "min": legacy.get("actions_per_session_min", 2),
                    "max": legacy.get("actions_per_session_max", 4),
                },
                "cooldown_seconds": 0,
                "required_actions": legacy.get("required_weekly_actions", []),
                "action_weights": legacy.get("optional_actions", {}),
                "params": {},
            }
        }
    }



def load_configs(paths: ConfigPaths) -> dict:
    networks = load_yaml_file(paths.networks)
    profiles = _resolve_env_values(load_yaml_file(paths.profiles))
    strategies = _normalize_legacy_strategies(load_yaml_file(paths.strategies))
    actions = load_yaml_file(paths.actions)
    risk = load_yaml_file(paths.risk)

    return {
        "networks": networks,
        "profiles": profiles,
        "strategies": strategies,
        "actions": actions,
        "risk": risk,
    }



def validate_profiles(cfg: dict) -> list[str]:
    errors: list[str] = []
    profiles = cfg.get("profiles", [])

    if not isinstance(profiles, list):
        return ["profiles.yaml: profiles must be a list"]

    names = set()
    enabled_profiles = []
    for p in profiles:
        name = p.get("name", "")
        if not name:
            errors.append("profiles.yaml: profile name is required")
            continue
        if name in names:
            errors.append(f"profiles.yaml: duplicate profile name '{name}'")
        names.add(name)

        if p.get("enabled", True):
            enabled_profiles.append(name)
            if not p.get("address"):
                errors.append(f"profiles.yaml: enabled profile '{name}' has empty address")
            if not p.get("private_key_env"):
                errors.append(f"profiles.yaml: enabled profile '{name}' missing private_key_env")

    if not enabled_profiles:
        errors.append("profiles.yaml: at least one enabled profile is required")

    return errors



def validate_strategies(cfg: dict) -> list[str]:
    errors: list[str] = []
    strategies = cfg.get("strategies", {})
    if not isinstance(strategies, dict) or not strategies:
        return ["strategies.yaml: at least one strategy is required"]

    for name, strategy in strategies.items():
        weight = strategy.get("weight", 1)
        if not isinstance(weight, int) or weight <= 0:
            errors.append(f"strategies.yaml: strategy '{name}' must have positive integer weight")

        aps = strategy.get("actions_per_session", {})
        min_actions = aps.get("min", 1)
        max_actions = aps.get("max", 1)
        if min_actions <= 0 or max_actions <= 0 or min_actions > max_actions:
            errors.append(
                f"strategies.yaml: strategy '{name}' has invalid actions_per_session min/max"
            )

    return errors



def validate_actions(cfg: dict) -> list[str]:
    errors: list[str] = []
    actions = cfg.get("actions", {})
    if not isinstance(actions, dict) or not actions:
        return ["actions.yaml: at least one action is required"]

    for name, action in actions.items():
        kind = action.get("kind")
        if kind not in {"tx", "faucet"}:
            errors.append(f"actions.yaml: action '{name}' has unsupported kind '{kind}'")
            continue

        if kind == "tx":
            for field in ["to", "abi_ref", "function"]:
                if not action.get(field):
                    errors.append(f"actions.yaml: tx action '{name}' missing '{field}'")
        if kind == "faucet" and not action.get("faucet_url"):
            errors.append(f"actions.yaml: faucet action '{name}' missing 'faucet_url'")

        pre_txs = action.get("pre_txs", [])
        if pre_txs and not isinstance(pre_txs, list):
            errors.append(f"actions.yaml: action '{name}' pre_txs must be a list")
            continue

        for idx, pre in enumerate(pre_txs):
            if not pre.get("to"):
                errors.append(f"actions.yaml: action '{name}' pre_txs[{idx}] missing 'to'")
            if not pre.get("function"):
                errors.append(f"actions.yaml: action '{name}' pre_txs[{idx}] missing 'function'")
            if not pre.get("abi_ref") and not pre.get("abi"):
                errors.append(
                    f"actions.yaml: action '{name}' pre_txs[{idx}] requires abi_ref or abi"
                )

    return errors



def config_health(bundle: dict) -> dict:
    errors: list[str] = []
    errors.extend(validate_profiles(bundle.get("profiles", {})))
    errors.extend(validate_strategies(bundle.get("strategies", {})))
    errors.extend(validate_actions(bundle.get("actions", {})))
    return {"ok": not errors, "errors": errors}
