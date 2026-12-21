"""Make a file of fake alerts, each with the correct answer attached.

Every name, address and event here is invented. The messy parts are on purpose:
mixed date formats, missing values, repeats, and tools that label things badly.

Usage: python3 generate_alerts.py --seed 2 --rows 1000 --out data/alerts.csv
"""
import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

FIELDS = ["time", "source", "tool_severity", "asset", "user", "message", "correct_level"]

# (correct level, source, messages). A few messages are vague or misleading on
# purpose, so no simple rule can get everything right.
SCENARIOS = [
    ("high", "identity", ["Sign-in succeeded after {n} failed attempts",
                          "Two sign-ins from countries 5000 miles apart within {m} minutes",
                          "Unusual sign-in activity"]),
    ("high", "identity", ["MFA turned off for admin account",
                          "Admin role granted outside change window",
                          "Account settings changed for privileged user"]),
    ("high", "endpoint", ["{big} files renamed in {m} minutes", "Security agent stopped by user",
                          "Unsigned program started from temp folder"]),
    ("high", "cloud", ["Storage bucket changed to public", "Database port opened to the internet",
                       "New access key created and used from unknown address"]),
    ("medium", "identity", ["{n} failed sign-ins, account locked", "Sign-in from new device",
                            "Password reset requested {n} times"]),
    ("medium", "email", ["User reported suspicious email", "Email link blocked after click"]),
    ("medium", "system", ["Certificate expires in {d} days", "Disk 9{d}% full",
                          "Backup failed {d} nights in a row"]),
    ("low", "identity", ["Failed sign-in", "Password changed by user", "MFA prompt timed out"]),
    ("low", "system", ["Backup finished late", "Update available", "Disk 7{d}% full",
                       "CRITICAL: monthly test alert, please ignore"]),
    ("low", "cloud", ["Port scan from approved scanner", "Access key rotated on schedule"]),
    ("low", "email", ["Newsletter marked as spam", "Bulk email delayed"]),
]
WEIGHTS = {"high": 1, "medium": 3, "low": 6}
ASSETS = ["laptop-{:02d}", "web-{:02d}", "db-{:02d}", "mail-{:02d}"]


def tool_label(rng, level):
    """The label the alerting tool gave. It is right a bit more than half the time."""
    return level if rng.random() < 0.55 else rng.choice(["high", "medium", "low", ""])


def make_rows(seed, rows):
    rng = random.Random(seed)
    clock = datetime(2026, 1, 5, 8, 0)
    out = []
    while len(out) < rows:
        if out and rng.random() < 0.08:                      # the same alert, sent again
            again = dict(rng.choice(out[-5:]))
            again["message"] = again["message"].upper() if rng.random() < 0.5 else again["message"] + " "
            out.append(again)
            continue
        level, source, messages = rng.choices(SCENARIOS, [WEIGHTS[s[0]] for s in SCENARIOS])[0]
        clock += timedelta(minutes=rng.randint(1, 45))
        text = rng.choice(messages).format(n=rng.randint(5, 60), m=rng.randint(2, 40), d=rng.randint(1, 9),
                                           big=rng.randint(300, 9000))
        style = rng.choice(["%Y-%m-%d %H:%M", "%m/%d/%Y %H:%M", "%Y-%m-%dT%H:%M:00"])
        out.append({
            "time": clock.strftime(style),
            "source": rng.choice([source, source.upper(), source.title()]),
            "tool_severity": tool_label(rng, level),
            "asset": rng.choice(ASSETS).format(rng.randint(1, 20)) if rng.random() > 0.05 else "",
            "user": f"user{rng.randint(1, 80):03d}@example.com" if rng.random() > 0.1 else "",
            "message": text,
            "correct_level": level,
        })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--rows", type=int, default=1000)
    ap.add_argument("--out", default="data/alerts.csv")
    a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(make_rows(a.seed, a.rows))
    print(f"Wrote {a.rows} fake alerts to {a.out}")


if __name__ == "__main__":
    main()
