"""Write _data/planning.json, the table on the Planning page, from a checkout of planning-watch.

planning-watch is private and this repository is public: copy only the fields listed in row().
"""

import calendar
import datetime as dt
import json
import pathlib
import re
import sys
import zoneinfo

OUTPUT = pathlib.Path(__file__).resolve().parents[2] / "_data" / "planning.json"
CLOSED = {"decided", "withdrawn"}
PORTAL = "https://planningsearch.harrow.gov.uk/"
LEAD_IN = re.compile(r"^(The (proposal|application) is for|The applicant (seeks|proposes))\s+", re.IGNORECASE)


def month_before(day):
    year, month = (day.year, day.month - 1) if day.month > 1 else (day.year - 1, 12)
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def listed(case, today):
    """Applications with an issue that are valid, and undecided or decided in the past month."""
    if case.get("issue") is None or not case.get("date_validated"):
        return False
    if case["status"] not in CLOSED:
        return True
    return (case.get("decision_date") or "") >= month_before(today).isoformat()


def words(value):
    return value.replace("_", " ").capitalize() if value else None


def summary(case):
    # The sentence from the assessment; Harrow's description until there is one.
    text = case.get("work") or case.get("description")
    # "The proposal is for a dormer" reads better in a table as "A dormer".
    text = LEAD_IN.sub("", text or "")
    return text[:1].upper() + text[1:] or None


def row(case):
    url = case.get("source_url") or ""
    return {
        "reference": case["reference"],
        "url": url if url.startswith(PORTAL) else None,
        "address": case["address"],
        "summary": summary(case),
        "status": words(case["status"]),
        "comments_by": case["deadline"],
        # Without Harrow's email the date is planning-watch's own estimate.
        "estimated": not case.get("letter_date"),
        "decision": case.get("decision_text") or words(case.get("decision")),
        "decision_date": case.get("decision_date"),
    }


def table(source, today):
    paths = sorted(pathlib.Path(source, "data", "applications").glob("*/case.json"))
    if not paths:
        raise SystemExit(f"No applications found under {source}")
    rows = [row(c) for c in (json.loads(p.read_text()) for p in paths) if listed(c, today)]
    return sorted(rows, key=lambda r: (r["comments_by"], r["reference"]), reverse=True)


def main(source, output=OUTPUT):
    today = dt.datetime.now(zoneinfo.ZoneInfo("Europe/London")).date()
    rows = table(source, today)
    # The date only moves when the rows do, so an unchanged table raises no pull request.
    if output.exists() and json.loads(output.read_text())["applications"] == rows:
        print("No change")
        return
    data = {"updated": today.isoformat(), "applications": rows}
    output.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(rows)} applications")


if __name__ == "__main__":
    main(sys.argv[1])
