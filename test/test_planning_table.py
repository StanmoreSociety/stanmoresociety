import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / ".github" / "scripts"))

import planning_table

CASE = {
    "issue": 1,
    "reference": "PL/1/26",
    "address": "1 High Street",
    "source_url": "https://planningsearch.harrow.gov.uk/planning/index.html?id=1",
    "status": "pending_consideration",
    "date_validated": "2026-12-01",
    "deadline": "2026-12-22",
    "draft": "object",
}


class PlanningTableTest(unittest.TestCase):
    def test_only_valid_issues_that_are_open_or_recently_decided(self):
        today = dt.date(2027, 3, 31)

        def listed(**changes):
            return planning_table.listed(CASE | changes, today)

        self.assertTrue(listed())
        self.assertFalse(listed(issue=None))
        self.assertFalse(listed(date_validated=None))
        # A month before 31 March is 28 February.
        self.assertTrue(listed(status="decided", decision_date="2027-02-28"))
        self.assertFalse(listed(status="decided", decision_date="2027-02-27"))
        self.assertFalse(listed(status="withdrawn"))

    def test_row_publishes_nothing_private(self):
        row = planning_table.row(CASE)
        self.assertEqual(
            set(row),
            {"reference", "url", "address", "summary", "status", "comments_by", "estimated", "decision", "decision_date"},
        )
        self.assertEqual(row["status"], "Pending consideration")

    def test_summary_falls_back_to_harrows_description(self):
        case = CASE | {"description": "Rear dormer"}
        self.assertEqual(planning_table.row(case)["summary"], "Rear dormer")
        self.assertEqual(planning_table.row(case | {"work": "A dormer."})["summary"], "A dormer.")

    def test_summary_drops_the_lead_in(self):
        for work in ("The proposal is for a dormer.", "The applicant seeks a dormer."):
            self.assertEqual(planning_table.summary({"work": work}), "A dormer.")
        self.assertIsNone(planning_table.summary({}))


if __name__ == "__main__":
    unittest.main()
