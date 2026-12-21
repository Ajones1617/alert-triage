"""Clean alerts, remove repeats, and score each one high, medium or low with a reason.

Usage: python3 triage.py data/alerts.csv --out results
"""
import argparse
import csv
import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

TIME_STYLES = ["%Y-%m-%d %H:%M", "%m/%d/%Y %H:%M", "%Y-%m-%dT%H:%M:%S"]
REPEAT_WINDOW = timedelta(minutes=10)

# (pattern, points, reason). Points add up. Change these to fit your own alerts.
RULES = [
    (r"succeeded after \d+ failed", 70, "sign-in worked after many failures"),
    (r"countries .* apart", 70, "sign-ins too far apart to be one person"),
    (r"mfa turned off|admin role granted", 70, "admin protection changed"),
    (r"files renamed", 70, "mass file changes"),
    (r"agent stopped", 60, "security tool switched off"),
    (r"unsigned program", 60, "unknown program ran"),
    (r"public|opened to the internet|unknown address", 70, "data or access exposed"),
    (r"account locked|requested \d+ times", 35, "repeated sign-in trouble"),
    (r"new device|suspicious|blocked", 30, "needs a person to check"),
    (r"expires in|disk 9\d%|backup failed", 30, "will break soon"),
    (r"test alert|approved scanner|on schedule", -60, "known and expected"),
]
TOOL_POINTS = {"high": 15, "medium": 5, "low": 0, "": 0}
HIGH, MEDIUM = 60, 25


def parse_time(text):
    for style in TIME_STYLES:
        try:
            return datetime.strptime(text.strip(), style)
        except ValueError:
            pass
    raise ValueError(f"Unknown time format: {text!r}")


def clean(row):
    """Put one raw alert into a single, predictable shape."""
    return {
        "time": parse_time(row["time"]),
        "source": row["source"].strip().lower(),
        "tool_severity": row["tool_severity"].strip().lower(),
        "asset": row["asset"].strip().lower() or "unknown",
        "user": row["user"].strip().lower() or "unknown",
        "message": " ".join(row["message"].split()).lower(),
        "correct_level": row.get("correct_level", ""),
    }


def drop_repeats(alerts):
    """Keep the first copy of an alert when the same one arrives again within the window."""
    kept, last_seen = [], {}
    for a in sorted(alerts, key=lambda a: a["time"]):
        key = (a["source"], a["asset"], a["user"], a["message"])
        if key in last_seen and a["time"] - last_seen[key] <= REPEAT_WINDOW:
            continue
        last_seen[key] = a["time"]
        kept.append(a)
    return kept


def score(alert):
    """Return (level, points, reasons). Every decision can be explained from the reasons."""
    points = TOOL_POINTS.get(alert["tool_severity"], 0)
    reasons = [f"tool said {alert['tool_severity']}"] if points else []
    for pattern, value, reason in RULES:
        if re.search(pattern, alert["message"]):
            points += value
            reasons.append(reason)
    level = "high" if points >= HIGH else "medium" if points >= MEDIUM else "low"
    return level, points, reasons or ["nothing matched"]


def run(path):
    with open(path, newline="") as f:
        raw = list(csv.DictReader(f))
    alerts = drop_repeats([clean(r) for r in raw])
    for a in alerts:
        a["level"], a["points"], a["reasons"] = score(a)
    return raw, alerts


def save(alerts, folder):
    """Write a decision log (SQLite) and the messages a team channel would get."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    db_path = folder / "decisions.db"
    db_path.unlink(missing_ok=True)
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE decisions (time TEXT, source TEXT, asset TEXT, user TEXT, message TEXT,"
                   " tool_severity TEXT, level TEXT, points INTEGER, reasons TEXT, correct_level TEXT)")
        db.executemany("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?)", [
            (a["time"].isoformat(), a["source"], a["asset"], a["user"], a["message"], a["tool_severity"],
             a["level"], a["points"], "; ".join(a["reasons"]), a["correct_level"]) for a in alerts])
    db.close()
    # Nothing is sent. The messages go to a file so they can be checked first.
    with open(folder / "messages.jsonl", "w") as f:
        for a in alerts:
            if a["level"] == "high":
                f.write(json.dumps({"text": f"HIGH: {a['message']} on {a['asset']} ({', '.join(a['reasons'])})"}) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("alerts")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    raw, alerts = run(a.alerts)
    save(alerts, a.out)
    counts = {lv: sum(x["level"] == lv for x in alerts) for lv in ("high", "medium", "low")}
    print(f"{len(raw)} alerts in, {len(raw) - len(alerts)} repeats removed, {len(alerts)} scored: {counts}")


if __name__ == "__main__":
    main()
