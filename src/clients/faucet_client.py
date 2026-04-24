from __future__ import annotations

import json
import time
import urllib.error
import urllib.request


class FaucetClient:
    def __init__(self, faucet_url: str):
        self.faucet_url = faucet_url

    def claim(self, payload: dict, dry_run: bool = False, timeout: int = 20) -> dict:
        if dry_run:
            return {
                "ok": True,
                "status": "dry_run",
                "error_code": None,
                "response": {"payload": payload},
            }

        max_attempts = 3
        backoff_seconds = 5.0
        last_error_code = "faucet_unknown_error"
        last_response = None

        for attempt in range(1, max_attempts + 1):
            try:
                body = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    self.faucet_url,
                    data=body,
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    try:
                        response_data = json.loads(raw)
                    except json.JSONDecodeError:
                        response_data = {"raw": raw}

                    if 200 <= resp.status < 300:
                        return {
                            "ok": True,
                            "status": "claimed",
                            "error_code": None,
                            "response": response_data,
                            "attempt": attempt,
                        }

                    last_error_code = f"http_{resp.status}"
                    last_response = response_data

            except urllib.error.HTTPError as exc:
                last_error_code = f"http_{exc.code}"
                last_response = {"message": str(exc)}
            except Exception as exc:
                last_error_code = f"faucet_error:{exc}"
                last_response = None

            if attempt < max_attempts:
                time.sleep(backoff_seconds)
                backoff_seconds *= 2

        return {
            "ok": False,
            "status": "error",
            "error_code": f"faucet_retries_exhausted:{last_error_code}",
            "response": last_response,
            "attempt": max_attempts,
        }
