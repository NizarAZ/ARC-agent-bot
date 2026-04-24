import unittest

from src.main import _should_stop_after_failure


class TestFailurePolicy(unittest.TestCase):
    def test_stop_on_error_stops_for_core_actions(self):
        self.assertTrue(_should_stop_after_failure(True, False))

    def test_allow_failure_overrides_stop_on_error(self):
        self.assertFalse(_should_stop_after_failure(True, True))

    def test_no_stop_when_stop_on_error_disabled(self):
        self.assertFalse(_should_stop_after_failure(False, False))


if __name__ == "__main__":
    unittest.main()
