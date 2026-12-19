"""P1-02,03,05 A03 M3/M8 T04/T05/T15. A control must validate the OS observer."""

import unittest

from capture import control_verified, event_row


class KernelTest(unittest.TestCase):
    def test_before_and_after_require_disjoint_tagged_both_outcomes(self):
        rows = [
            {"role": r, "op": "network-outbound", "kind": "ip", "port": p, "result": d}
            for i, r in enumerate(("before", "after"))
            for p, d in [(18149 + i, "allow"), (18249 + i, "deny")]
        ]
        self.assertTrue(control_verified(rows, 18149))
        for i in range(len(rows)):
            self.assertFalse(control_verified(rows[:i] + rows[i + 1 :], 18149))
        self.assertFalse(control_verified(rows + [rows[0]], 18149))

    def test_filter_and_scrub(self):
        sample = {
            "timestamp": "2026-12-18 19:49:18.671448+0530",
            "eventMessage": "Sandbox: Python(100) deny(1) network-outbound remote:*:443\nTAG-api",
        }
        self.assertIsNone(event_row(sample, "wrong"))
        row = event_row(sample, "TAG")
        self.assertEqual(
            (row["pid"], row["op"], row["role"], row["result"], row["port"]),
            (100, "network-outbound", "api", "deny", 443),
        )
        sample["eventMessage"] = (
            "Sandbox: Python(100) deny(1) network-outbound /private/placeholder\nTAG-api"
        )
        self.assertNotIn("placeholder", str(event_row(sample, "TAG")))
        self.assertEqual(event_row(sample, "TAG")["kind"], "non-ip")

    def test_coalesced_events_and_unattributed_denials(self):
        e = {
            "timestamp": "2026-12-18 19:49:18.671448+0530",
            "eventMessage": "3 duplicate reports for Sandbox: ollama(101) allow network-outbound remote:*:12345\nTAG-ollama-ip",
        }
        self.assertEqual(event_row(e, "TAG")["occurrences"], 3)
        e["eventMessage"] = "Sandbox: ollama(101) deny(1) network-outbound\nTAG-ollama-other"
        self.assertEqual(event_row(e, "TAG")["kind"], "other")
        e["eventMessage"] = (
            "Sandbox: ollama(101) deny(1) network-outbound /private/var/run/mDNSResponder\nTAG-ollama-other"
        )
        self.assertEqual(event_row(e, "TAG")["kind"], "resolver")
        e["eventMessage"] = "Sandbox: ollama(101) deny(1) network-outbound\nTAG-ollama-ip"
        self.assertEqual(event_row(e, "TAG")["kind"], "ip")


if __name__ == "__main__":
    unittest.main()
