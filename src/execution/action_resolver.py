from __future__ import annotations

from datetime import datetime, timedelta, timezone



def _resolve_path(path: str, ctx: dict):
    current = ctx
    for token in path.split("."):
        if isinstance(current, dict):
            if token not in current:
                raise KeyError(path)
            current = current[token]
            continue

        if hasattr(current, token):
            current = getattr(current, token)
            continue

        raise KeyError(path)

    return current



def resolve_value(value, ctx: dict):
    if isinstance(value, dict):
        return {k: resolve_value(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve_value(v, ctx) for v in value]
    if not isinstance(value, str):
        return value

    try:
        return _resolve_path(value, ctx)
    except KeyError:
        return value



def _coerce_arg_types(value):
    if isinstance(value, list):
        return [_coerce_arg_types(v) for v in value]
    if isinstance(value, dict):
        return {k: _coerce_arg_types(v) for k, v in value.items()}
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return value



def _build_runtime_ctx(ctx: dict, deadline: int | None) -> dict:
    runtime_ctx = dict(ctx)
    runtime_ctx["computed"] = {"deadline": deadline}
    return runtime_ctx



def resolve_tx_spec(action_spec: dict, ctx: dict) -> dict:
    deadline_seconds = action_spec.get("deadline_seconds")
    deadline = None
    if deadline_seconds is not None:
        deadline = int((datetime.now(timezone.utc) + timedelta(seconds=int(deadline_seconds))).timestamp())

    runtime_ctx = _build_runtime_ctx(ctx, deadline)

    args = resolve_value(action_spec.get("arg_mapping", []), runtime_ctx)
    value = resolve_value(action_spec.get("value", "0"), runtime_ctx)

    return {
        "to": resolve_value(action_spec.get("to"), runtime_ctx),
        "function": action_spec.get("function"),
        "args": _coerce_arg_types(args if isinstance(args, list) else [args]),
        "value": int(_coerce_arg_types(value)),
        "slippage_bps": action_spec.get("slippage_bps"),
        "deadline": deadline,
    }



def resolve_faucet_payload(action_spec: dict, ctx: dict) -> dict:
    payload = action_spec.get("payload", {})
    return resolve_value(payload, ctx)



def resolve_pre_txs(action_spec: dict, ctx: dict) -> list[dict]:
    pre_txs = action_spec.get("pre_txs", [])
    resolved = []
    for item in pre_txs:
        entry = {"abi_ref": item.get("abi_ref"), "tx_spec": resolve_tx_spec(item, ctx)}
        if "abi" in item:
            entry["abi"] = item["abi"]
        resolved.append(entry)
    return resolved
