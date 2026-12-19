"""A03 T05. Independent per-role coverage may not rely on controls alone."""

import unittest
from copy import deepcopy

from review import examine


class Coverage(unittest.TestCase):
    def setUp(self):
        self.report = {
            "python_model_connects": 2,
            "chrome_external_attempts": 1,
            "paired_loopback_connections": {"ollama_runner": 3},
        }
        self.rows = [
            {
                "role": r,
                "result": res,
                "kind": "ip",
                "port": p,
                "occurrences": n,
                "op": "network-outbound",
            }
            for r, res, p, n in [
                ("control", "deny", 443, 1),
                ("api", "allow", 11449, 2),
                ("browser", "allow", 18149, 4),
                ("browser", "deny", 443, 1),
                ("ollama", "allow", 12345, 7),
            ]
        ]

    def test_empty_or_missing_events(self):
        self.assertFalse(examine(self.rows, self.report, 4, {12345}))
        for i in range(len(self.rows)):
            self.assertTrue(examine(self.rows[:i] + self.rows[i + 1 :], self.report, 4, {12345}))

    def test_unexpected_allowance(self):
        extra = deepcopy(self.rows[-1])
        extra["port"] = 7777
        self.assertTrue(examine(self.rows + [extra], self.report, 4, {12345}))

    def test_missed_denied_probe(self):
        self.report["chrome_external_attempts"] = 2
        self.assertTrue(examine(self.rows, self.report, 4, {12345}))

    def test_missed_model_connection(self):
        self.rows[1]["occurrences"] = 1
        self.assertTrue(examine(self.rows, self.report, 4, {12345}))


if __name__ == "__main__":
    unittest.main()
