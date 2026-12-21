"""Compare the scores with the correct answers, and with simply trusting the tool's own label.

Usage: python3 evaluate.py data/alerts.csv
"""
import argparse
from collections import Counter

from triage import run


def measure(alerts, field):
    """How well does `field` pick out the alerts that are really high?"""
    truth = [a["correct_level"] == "high" for a in alerts]
    guess = [a[field] == "high" for a in alerts]
    caught = sum(t and g for t, g in zip(truth, guess))
    return {
        "really_high": sum(truth), "marked_high": sum(guess), "caught": caught,
        "missed": sum(truth) - caught, "false_alarms": sum(guess) - caught,
        "right_level": sum(a[field] == a["correct_level"] for a in alerts) / len(alerts),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("alerts")
    _, alerts = run(ap.parse_args().alerts)
    print(f"{len(alerts)} alerts after removing repeats\n")
    for name, field in (("Tool's own label", "tool_severity"), ("This project", "level")):
        m = measure(alerts, field)
        print(f"{name}: caught {m['caught']} of {m['really_high']} high alerts, "
              f"{m['false_alarms']} false alarms, right level {m['right_level']:.0%}")
    for title, wrong in (
        ("High alerts it missed", [a for a in alerts if a["correct_level"] == "high" and a["level"] != "high"]),
        ("Marked high by mistake", [a for a in alerts if a["correct_level"] != "high" and a["level"] == "high"]),
    ):
        print(f"\n{title}:")
        for message, n in Counter(a["message"] for a in wrong).most_common(5):
            print(f"  {n} x {message}")


if __name__ == "__main__":
    main()
