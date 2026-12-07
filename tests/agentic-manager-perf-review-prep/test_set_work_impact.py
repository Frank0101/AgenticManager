"""Unit tests for skills/agentic-manager-perf-review-prep/scripts/set_work_impact.py.
Run with: python3 tests/run.py agentic-manager-perf-review-prep
"""

import os
import re
import sys
import unittest

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(TEST_DIR))
sys.path.insert(0, os.path.join(REPO_ROOT, "skills",
                os.path.basename(TEST_DIR), "scripts"))
import common  # noqa: E402
import set_work_impact  # noqa: E402
sys.path.insert(0, TEST_DIR)
from prep_fixture import EARLIER, PREP, WORK_IMPACT_CONTENT, temp_output, write_prep  # noqa: E402

BILLING, RETIREMENT = WORK_IMPACT_CONTENT["initiatives"]


class SetWorkImpactTest(unittest.TestCase):
    def test_set_work_impact(self):
        # name: (the value, what is written, or the problem expected):
        # written most recent first, by the latest day of each initiative's
        # evidence, those with none dated last; refused, writing nothing,
        # with every problem and the input, by
        # work_impact_content_problems(), whose cases test_common.py holds.
        # A value with no earlier work is given EARLIER's.
        undated = {"title": "Promotion case", "impact": "The manager has a promotion case to put forward.",
                   "paragraph": "Jane prepared a promotion case.", "evidence": ["C1"]}
        cases = [("as written", WORK_IMPACT_CONTENT, WORK_IMPACT_CONTENT),
                 ("given oldest first", {"initiatives": [
                  RETIREMENT, BILLING]}, WORK_IMPACT_CONTENT),
                 ("an undated one first", {"initiatives": [undated, RETIREMENT, BILLING]},
                  {"initiatives": [BILLING, RETIREMENT, undated]}),
                 ("a citation data.json doesn't hold", {"initiatives": [{**BILLING, "evidence": ["G9"]}]},
                  "names G9, which the brief doesn't hold")]
        for name, value, expected in cases:
            value = {"earlier": EARLIER, **value}
            expected = {"earlier": EARLIER, **
                        expected} if isinstance(expected, dict) else expected
            with self.subTest(name):
                folder = temp_output(self)
                write_prep(folder, work_impact_content=None, report=False)
                path = os.path.join(folder, PREP, common.WORK_IMPACT_CONTENT)
                if isinstance(expected, dict):
                    self.assertEqual(common.read_json(
                        set_work_impact.set_work_impact(PREP, value)), expected)
                    continue
                with self.assertRaisesRegex(SystemExit, f"{re.escape(expected)}(.|\n)*"
                                            "python3 set_work_impact.py --prep(.|\n)*END_OF_INPUT"):
                    set_work_impact.set_work_impact(PREP, value)
                self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
