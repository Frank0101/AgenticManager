"""Unit tests for skills/agentic-manager-perf-review-prep/scripts/review_prep.py.
Run with: python3 tests/run.py agentic-manager-perf-review-prep
"""

import os
import sys
import unittest

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(TEST_DIR))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills",
                os.path.basename(TEST_DIR), "scripts"))
import common  # noqa: E402
import review_prep  # noqa: E402
sys.path.insert(0, TEST_DIR)
from prep_fixture import (OBSERVATIONS_CONTENT, PREP, REVIEW_BRIEF, REVIEW_CONTENT, STEP_CHANGE_CONTENT,  # noqa: E402
                          VS_VALUES_CONTENT, WORK_IMPACT_CONTENT, temp_output, write_prep)


class ReviewPrepTest(unittest.TestCase):
    def test_start(self):
        # The brief holds every agent's answer, by its task, and what they
        # cite; the task its protocol, the brief and how to submit.
        folder = temp_output(self)
        write_prep(folder, report=False)
        started = review_prep.start(PREP)
        self.assertEqual(common.read_json(started["brief"]), REVIEW_BRIEF)
        with open(started["task"].removeprefix("Task review: "), encoding="utf-8") as f:
            task = f.read()
        for part in ("# Review what the report's agents wrote", started["brief"], common.REVIEW_SHAPE,
                     f"set_review.py --prep {PREP} <<'END_OF_INPUT'", "jira_ticket.py --key"):
            self.assertIn(part, task)
        self.assertNotIn("{{", task)

    def test_fix(self):
        # A task for each section a finding names, in the report's order,
        # each with its findings, before how to submit, and its answer's
        # path; none with no finding.
        folder = temp_output(self)
        write_prep(folder, report=False)
        cases = [("findings in two sections", REVIEW_CONTENT, ["vs-values", "work-impact"]),
                 ("no finding", {"findings": []}, [])]
        for name, review, expected in cases:
            with self.subTest(name):
                common.write_prep_file(PREP, common.REVIEW_CONTENT, review)
                tasks = review_prep.fix(PREP)["tasks"]
                self.assertEqual([line.split(":", 1)[0] for line in tasks], [
                                 f"Task {task}" for task in expected])
                for line in tasks:
                    section = line.split(":", 1)[0].removeprefix("Task ")
                    with open(line.split(": ", 1)[1], encoding="utf-8") as f:
                        task = f.read()
                    answer = dict((task, name) for name, task,
                                  _ in common.agent_files())[section]
                    for finding in review["findings"]:
                        (self.assertIn if finding["section"] == section else self.assertNotIn)(
                            finding["finding"], task)
                    self.assertIn(os.path.join(folder, PREP, answer), task)
                    self.assertLess(task.index(
                        "## What a review found"), task.index("## Submit"))


if __name__ == "__main__":
    unittest.main()
