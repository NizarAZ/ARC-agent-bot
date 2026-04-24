import json
import urllib.error
import unittest
from unittest.mock import patch

from src.clients.faucet_client import FaucetClient


class _FakeResponse:
    def __init__(self, status: int, payload: dict):
        self.status = status
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestFaucetClient(unittest.TestCase):
    def test_retries_exhausted(self):
        client = FaucetClient("https://example.test/faucet")

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with patch("time.sleep") as sleep_mock:
                result = client.claim(payload={"x": 1}, dry_run=False, timeout=1)

        self.assertFalse(result["ok"])
        self.assertTrue(result["error_code"].startswith("faucet_retries_exhausted:"))
        self.assertEqual(result["attempt"], 3)
        self.assertEqual(sleep_mock.call_count, 2)

    def test_succeeds_after_retry(self):
        client = FaucetClient("https://example.test/faucet")
        side_effects = [
            urllib.error.URLError("down"),
            _FakeResponse(200, {"ok": True}),
        ]

        with patch("urllib.request.urlopen", side_effect=side_effects):
            with patch("time.sleep") as sleep_mock:
                result = client.claim(payload={"x": 1}, dry_run=False, timeout=1)

        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "claimed")
        self.assertEqual(result["attempt"], 2)
        self.assertEqual(sleep_mock.call_count, 1)


if __name__ == "__main__":
    unittest.main()
