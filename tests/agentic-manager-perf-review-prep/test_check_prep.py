"""Unit tests for skills/agentic-manager-perf-review-prep/scripts/check_prep.py.
Run with: python3 tests/run.py agentic-manager-perf-review-prep
"""

import os
import sys
import unittest
from datetime import date

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(TEST_DIR))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills",
                os.path.basename(TEST_DIR), "scripts"))
import check_prep  # noqa: E402
import common  # noqa: E402
sys.path.insert(0, TEST_DIR)
from prep_fixture import (REVIEW_BRIEF, REVIEW_CONTENT, VS_VALUES_CONTENT, WORK_IMPACT_CONTENT, OBSERVATIONS_CONTENT, STEP_CHANGE_CONTENT, MANAGER_FEEDBACK, NOTES, OTHER_FEEDBACK, PERSON, PREVIOUS_FEEDBACK, PREP,
                          SLACK, DATA, WORK_RAW, temp_output, write_prep)  # noqa: E402

TODAY = date(2026, 11, 10)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.folder = temp_output(self)

    def test_a_prep_the_scripts_wrote_passes(self):
        write_prep(self.folder)
        # Names starting with a dot, such as .DS_Store, aren't the prep's.
        for folder in ("", common.CHARTS_DIR):
            open(os.path.join(self.folder, PREP, folder, ".DS_Store"), "w").close()
        self.assertEqual(check_prep.check_prep(
            PREP, today=TODAY), {"ok": True, "errors": []})

    def test_a_reviewed_prep(self):
        # name: (the review's files written, expected in the errors, or None
        # for none): once the review starts, its brief and findings are the
        # prep's too, its findings by their rules.
        cases = [("reviewed", {common.REVIEW_BRIEF: REVIEW_BRIEF, common.REVIEW_CONTENT: REVIEW_CONTENT}, None),
                 ("findings not yet recorded", {
                  common.REVIEW_BRIEF: REVIEW_BRIEF}, "missing review_content.json"),
                 ("findings breaking a rule", {common.REVIEW_BRIEF: REVIEW_BRIEF,
                                               common.REVIEW_CONTENT: {"findings": [{"section": "jira",
                                                                                     "finding": "Wrong."}]}},
                  "review_content.json: review_content.json's finding 1's section must be one of")]
        for name, files, expected in cases:
            with self.subTest(name):
                write_prep(self.folder)
                for file in (common.REVIEW_BRIEF, common.REVIEW_CONTENT):
                    if os.path.exists(path := os.path.join(self.folder, PREP, file)):
                        os.remove(path)
                for file, value in files.items():
                    common.write_prep_file(PREP, file, value)
                errors = " ".join(check_prep.check_prep(
                    PREP, today=TODAY)["errors"])
                if expected is None:
                    self.assertEqual(errors, "")
                else:
                    self.assertIn(expected, errors)

    def test_failures(self):
        # name: (changes to the prep's files, by write_prep()'s arguments,
        # each None when missing, extra file, expected in the errors)
        cases = [("a file more", {}, "notes.md", "move notes.md to your own scratch folder"),
                 ("no person", {"person": None},
                  None, "_charts, person.json"),
                 ("no current manager feedback", {"manager": None},
                  None, "missing manager_feedback.json"),
                 ("no other feedback", {"other": None},
                  None, "missing other_feedback.json"),
                 ("no previous feedback", {"previous": None},
                  None, "missing previous_feedback.json"),
                 ("no self-reflection", {"self_feedback": None},
                  None, "missing self_feedback.json"),
                 ("no notes", {"notes": None}, None, "missing notes.json"),
                 ("no Slack summary", {"slack": None},
                  None, "missing slack.json"),
                 ("a period that breaks a rule", {"person": {**PERSON, "end": "2026-12-31"}}, None,
                  "person.json: the period ends on 31/12/2026"),
                 ("only the source of step 1", {"person": {**PERSON, "sources": {
                     "jira-api": PERSON["sources"]["jira-api"]}}},
                  None, "person.json: the sources must be jira-api, github-cli, notion-mcp, slack-mcp, logseq-fs"),
                 ("a source that breaks a rule", {"person": {**PERSON, "sources": {
                     **PERSON["sources"], "slack-mcp": {}}}}, None, "person.json: slack-mcp must be"),
                 ("a current manager feedback that breaks a rule", {"manager": {"text": "Strong"}}, None,
                  "manager_feedback.json: the current manager feedback must have the parts"),
                 ("a previous feedback that breaks a rule",
                  {"previous": {**PREVIOUS_FEEDBACK,
                                "going_well": [{"point": "a", "values": ["Good"]}]}}, None,
                  "previous_feedback.json: the previous feedback's going_well"),
                 ("an other feedback that breaks a rule", {"other": {**OTHER_FEEDBACK, "context": [""]}}, None,
                  "other_feedback.json: the other feedback's context must be a list of points"),
                 ("notes dated outside the period", {"notes": {**NOTES, "going_well": [
                     {**NOTES["going_well"][0], "evidence": [
                         {**NOTES["going_well"][0]["evidence"][0], "date": "2026-06-30"}]}]}},
                  None, "notes.json: the notes summary's going_well: 'Presented the migration to the wider team'...'s "
                  "evidence must each be of a day"),
                 ("no data", {"data": None}, None, "_charts, data.json"),
                 ("data changed by hand", {"data": {**DATA, "jira": {**DATA["jira"], "focus": []}}},
                  None, "data.json: data.json doesn't match the raw files, summaries and company values it is built from"),
                 ("a raw file missing", {"raw_work": {"jira": WORK_RAW["jira"], "github": WORK_RAW["github"]}},
                  None, "data.json: the work's raw files are missing"),
                 ("a raw file that breaks its rules", {"raw_work": {**WORK_RAW, "github": {
                     **WORK_RAW["github"], "start": "2026-08-01"}}}, None, "data.json: the github raw file is for"),
                 ("no observations content", {"observations_content": None},
                  None, "missing observations_content.json"),
                 ("observations content that breaks a rule", {"observations_content": {**OBSERVATIONS_CONTENT, "to_improve": {"recap": "", "self": []}}},
                  None, "observations_content.json: observations_content.json's to_improve is empty"),
                 ("no VS Values", {"vs_values_content": None},
                  None, "missing vs_values_content.json"),
                 ("VS Values out of order", {"vs_values_content": {"values": VS_VALUES_CONTENT["values"][::-1]}},
                  None, "vs_values_content.json: vs_values_content.json must list the green values first"),
                 ("no step change", {"step_change_content": None},
                  None, "missing step_change_content.json"),
                 ("a step change row missing", {"step_change_content": {**STEP_CHANGE_CONTENT, "rows": STEP_CHANGE_CONTENT["rows"][:1]}},
                  None, "step_change_content.json: step_change_content.json has no row for P-I1, P-I2"),
                 ("no work and impact", {"work_impact_content": None},
                  None, "missing work_impact_content.json"),
                 ("work and impact out of order", {"work_impact_content": {
                     **WORK_IMPACT_CONTENT, "initiatives": WORK_IMPACT_CONTENT["initiatives"][::-1]}},
                  None, "work_impact_content.json: work_impact_content.json's initiatives must come most recent first"),
                 ("no report", {"report": False},
                  None, "_Review_Prep.md, _charts"),
                 ("a chart more", {}, "_charts/extra.svg",
                  "_charts: the folder must hold only"),
                 ("a figure changed by hand", {}, ("{report}", '">1</a> (1 Task)', '">2</a> (1 Task)'),
                  "_Review_Prep.md: the report's Jira cell for created doesn't show data.json"),
                 ("a Slack point with no evidence", {"slack": {**SLACK, "going_well": [
                     {**SLACK["going_well"][0], "evidence": []}]}},
                  None, "slack.json: the Slack summary's going_well must be a list of points")]
        for i, (name, changes, extra, expected) in enumerate(cases):
            with self.subTest(name):
                prep = f"Case-{i}_26-11-10"
                files = {"person": PERSON, "manager": MANAGER_FEEDBACK, "other": OTHER_FEEDBACK,
                         "previous": PREVIOUS_FEEDBACK, "notes": NOTES, "data": DATA, "slack": SLACK,
                         **changes}
                write_prep(self.folder, prep=prep, **files)
                if isinstance(extra, tuple):
                    path = os.path.join(self.folder, prep, extra[0].format(
                        report=common.report_name(prep)))
                    with open(path, encoding="utf-8") as f:
                        text = f.read()
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(text.replace(extra[1], extra[2], 1))
                elif extra:
                    open(os.path.join(self.folder, prep, extra), "w").close()
                result = check_prep.check_prep(prep, today=TODAY)
                self.assertFalse(result["ok"])
                self.assertIn(expected, " ".join(result["errors"]))


if __name__ == "__main__":
    unittest.main()
