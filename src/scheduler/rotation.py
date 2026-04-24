from __future__ import annotations

from typing import Any



def select_profile(
    profiles_cfg: dict,
    checkpoints,
    network_name: str,
    requested_profile: str | None = None,
) -> dict[str, Any]:
    profiles = profiles_cfg.get("profiles", [])
    eligible = [
        p
        for p in profiles
        if p.get("enabled", True) and network_name in p.get("networks", [network_name])
    ]

    if not eligible:
        raise ValueError("No enabled profile available for selected network")

    if requested_profile:
        for profile in eligible:
            if profile.get("name") == requested_profile:
                return profile
        raise ValueError(f"Requested profile '{requested_profile}' not available")

    cursor = int(checkpoints.get("profile_cursor", 0))
    profile = eligible[cursor % len(eligible)]
    checkpoints.set("profile_cursor", (cursor + 1) % len(eligible))
    return profile



def select_strategy(
    strategies_cfg: dict,
    profile: dict,
    checkpoints,
    requested_strategy: str | None = None,
) -> tuple[str, dict[str, Any]]:
    all_strategies = strategies_cfg.get("strategies", {})
    if not all_strategies:
        raise ValueError("No strategies configured")

    allowed = profile.get("strategies") or list(all_strategies.keys())
    allowed = [name for name in allowed if name in all_strategies]
    if not allowed:
        allowed = list(all_strategies.keys())
    if not allowed:
        raise ValueError(f"Profile '{profile.get('name')}' has no valid strategies")

    if requested_strategy:
        if requested_strategy not in allowed:
            raise ValueError(
                f"Requested strategy '{requested_strategy}' is not allowed for profile '{profile.get('name')}'"
            )

        rotation_state = checkpoints.get("strategy_rotation", {})
        profile_name = profile.get("name", "default")
        profile_state = dict(rotation_state.get(profile_name, {}))
        for name in allowed:
            profile_state[name] = int(profile_state.get(name, 0))
        rotation_state[profile_name] = profile_state
        checkpoints.set("strategy_rotation", rotation_state)

        return requested_strategy, all_strategies[requested_strategy]

    rotation_state = checkpoints.get("strategy_rotation", {})
    profile_name = profile.get("name", "default")
    profile_state = dict(rotation_state.get(profile_name, {}))

    total_weight = 0
    score_map: dict[str, int] = {}
    for name in allowed:
        weight = int(all_strategies[name].get("weight", 1))
        total_weight += weight
        score_map[name] = int(profile_state.get(name, 0)) + weight

    picked = sorted(score_map.items(), key=lambda item: (-item[1], item[0]))[0][0]
    score_map[picked] -= total_weight

    rotation_state[profile_name] = score_map
    checkpoints.set("strategy_rotation", rotation_state)

    return picked, all_strategies[picked]
