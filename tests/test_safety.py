import unittest

from src.safety.budget_guard import within_limits


class TestSafety(unittest.TestCase):
    def test_budget_guard(self):
        self.assertTrue(within_limits(3, 5))
        self.assertFalse(within_limits(6, 5))


if __name__ == "__main__":
    unittest.main()
