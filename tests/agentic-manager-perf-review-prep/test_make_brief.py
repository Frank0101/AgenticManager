"""Unit tests for skills/agentic-manager-perf-review-prep/scripts/make_brief.py.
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
import make_brief  # noqa: E402
sys.path.insert(0, TEST_DIR)
from prep_fixture import VS_VALUES_BRIEF, OBSERVATIONS_BRIEF, DATA, PERSON, PREP, STEP_CHANGE_BRIEF, VALUES, WORK_IMPACT_BRIEF, temp_output, write_prep  # noqa: E402


class MakeBriefTest(unittest.TestCase):
    def test_build_briefs(self):
        # The fixture's briefs, worked out by hand from its data.json: each
        # table's points in its order, a point naming two values with both;
        # the observations' with the values and the work's main focus, VS
        # Values' with the values and the points of going well and to improve
        # with their ids, the self-reflection's too, the step change's with the points' ids and the previous feedback, the
        # work's with its items grouped, each group by its latest, and the
        # points with their ids, the previous feedback's and the
        # self-reflection's too; each feedback null when it has none.
        self.assertEqual((make_brief.build_observations_brief(PERSON, DATA), make_brief.build_step_change_brief(PERSON, DATA),
                          make_brief.build_vs_values_brief(PERSON, DATA), make_brief.build_work_impact_brief(PERSON, DATA)),
                         (OBSERVATIONS_BRIEF, STEP_CHANGE_BRIEF, VS_VALUES_BRIEF, WORK_IMPACT_BRIEF))
        none = {**DATA, "previous": None, "self": None}
        for name, brief in (("step change", make_brief.build_step_change_brief(PERSON, none)),
                            ("work", make_brief.build_work_impact_brief(PERSON, none))):
            with self.subTest(name):
                self.assertIsNone(brief["previous"])
        for name, brief in (("work", make_brief.build_work_impact_brief(PERSON, none)),
                            ("values", make_brief.build_vs_values_brief(PERSON, none))):
            with self.subTest(name):
                self.assertIsNone(brief["self"])

    def test_write_briefs(self):
        # All four written to the prep folder, the observations' and VS
        # Values' with the config's company values.
        folder = temp_output(self)
        write_prep(folder, observations_brief=None, vs_values_brief=None,
                   step_change_brief=None, work_impact_brief=None, report=False)
        self.assertEqual([common.read_json(path) for path in make_brief.write_briefs(PREP)],
                         [OBSERVATIONS_BRIEF, STEP_CHANGE_BRIEF, VS_VALUES_BRIEF, WORK_IMPACT_BRIEF])

    def test_a_group_lists_every_item(self):
        # A group lists every item, the newest first, each a line, however
        # many it holds.
        prs = [{"repo": "acme/billing", "number": n, "title": f"Change {n}", "url": f"https://github.com/acme/billing/pull/{n}",
                "date": f"2026-09-{n:02d}", "lines": 1, "files": 1} for n in range(1, 13)]
        data = {**DATA, "github": {**
                                   DATA["github"], "opened": [], "merged": prs}}
        group = make_brief.build_work_impact_brief(PERSON, data)[
            "pull_requests"][0]
        self.assertEqual(group["prs"], [
                         f"#{n} · Change {n} · 2026-09-{n:02d}" for n in range(12, 0, -1)])


if __name__ == "__main__":
    unittest.main()
