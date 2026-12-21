"""Run with: python3 -m unittest"""
import unittest
from datetime import datetime

from generate_alerts import make_rows
from triage import clean, drop_repeats, parse_time, score


def alert(message, tool="", time="2026-01-05 08:00", asset="web-01"):
    return clean({"time": time, "source": "Cloud", "tool_severity": tool, "asset": asset,
                  "user": "", "message": message})


class TriageTests(unittest.TestCase):
    def test_all_time_formats_mean_the_same_moment(self):
        for text in ("2026-01-05 08:00", "01/05/2026 08:00", "2026-01-05T08:00:00"):
            self.assertEqual(parse_time(text), datetime(2026, 1, 5, 8, 0))

    def test_unknown_time_format_is_an_error(self):
        with self.assertRaises(ValueError):
            parse_time("last Tuesday")

    def test_missing_values_become_unknown(self):
        self.assertEqual(alert("x")["user"], "unknown")

    def test_repeat_within_window_is_removed(self):
        a, b = alert("Failed sign-in"), alert("FAILED  sign-in ", time="2026-01-05 08:09")
        self.assertEqual(len(drop_repeats([a, b])), 1)

    def test_same_alert_later_or_elsewhere_is_kept(self):
        rows = [alert("Failed sign-in"), alert("Failed sign-in", time="2026-01-05 09:00"),
                alert("Failed sign-in", asset="web-02")]
        self.assertEqual(len(drop_repeats(rows)), 3)

    def test_exposed_data_is_high_with_a_reason(self):
        level, _, reasons = score(alert("Storage bucket changed to public"))
        self.assertEqual(level, "high")
        self.assertIn("data or access exposed", reasons)

    def test_loud_test_alert_stays_low(self):
        self.assertEqual(score(alert("CRITICAL: monthly test alert, please ignore", tool="high"))[0], "low")

    def test_tool_label_alone_cannot_make_an_alert_high(self):
        self.assertEqual(score(alert("Update available", tool="high"))[0], "low")

    def test_generator_is_repeatable(self):
        self.assertEqual(make_rows(7, 50), make_rows(7, 50))

    def test_fake_data_uses_only_example_addresses(self):
        for row in make_rows(7, 300):
            self.assertTrue(row["user"] == "" or row["user"].endswith("@example.com"))


if __name__ == "__main__":
    unittest.main()
