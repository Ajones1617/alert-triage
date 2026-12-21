# Alert triage

Sorts incoming alerts by urgency so a small team sees the serious ones first. Every decision comes with a reason.

## The problem

A team gets more alerts than it can read. Urgent ones sit in the same list as routine ones, and the tool's own labels are often wrong, so real problems get missed.

## What it does

1. Reads alerts from a CSV file.
2. Cleans them into one format and removes repeats sent within 10 minutes.
3. Scores each one high, medium or low, with the reason.
4. Logs every decision in a small database and writes a message for each high alert.

Nothing is sent anywhere. The messages go to a file so a person can check them first.

## Results

I ran it on 1,000 fake alerts. After removing 90 repeats, 910 were scored and 78 of those were really high.

| | High alerts caught | False alarms | Right level overall |
| --- | --- | --- | --- |
| Trusting the tool's own label | 53 of 78 | 101 | 67% |
| This project | 70 of 78 | 0 | 99% |

**What it missed:** all 8 misses were vague messages, like "Unusual sign-in activity". The words alone don't say enough, so those need more detail or a person.

**How far to trust this:** the rules and the fake alerts were written together, so these numbers are better than real alerts would give. On real data I would expect more misses and some false alarms, and I would tune the rules on one set and test on another.

## The data

All of it is made up by `generate_alerts.py`, and each alert carries its correct answer so the scoring can be checked. No real company, person or system appears.

## Run it

Needs Python 3.12 or newer and nothing else.

```bash
python3 generate_alerts.py
python3 triage.py data/alerts.csv
python3 evaluate.py data/alerts.csv
python3 -m unittest
```

To see which sources create the most high alerts:

```bash
python3 -m sqlite3 results/decisions.db "$(cat report.sql)"
```

## Files

- `generate_alerts.py`: makes the fake alerts
- `triage.py`: cleans, scores and logs them
- `evaluate.py`: compares the scores with the correct answers
- `report.sql`: a summary by source
- `test_triage.py`: 10 tests

## About this project

This is a fresh, small version of a kind of workflow I've built before, with all names and data made up. I used Claude as a coding assistant.
