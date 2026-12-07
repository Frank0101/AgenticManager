"""Unit tests for skills/agentic-manager-perf-review-prep/scripts/set_vs_values.py.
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
import set_vs_values  # noqa: E402
sys.path.insert(0, TEST_DIR)
from prep_fixture import PREP, VS_VALUES_CONTENT, temp_output, write_prep  # noqa: E402


class SetVsValuesTest(unittest.TestCase):
    def test_set_vs_values(self):
        # Written once it has a line for each of data.json's values; refused,
        # writing nothing, with every problem.
        folder = temp_output(self)
        write_prep(folder, vs_values_content=None, report=False)
        cases = [("a value missing", {"values": VS_VALUES_CONTENT["values"][:1]}, "a line for each company value"),
                 ("not a list", {"values": None}, "vs_values_content.json must be")]
        for name, value, expected in cases:
            with self.subTest(name), self.assertRaisesRegex(SystemExit, f"{expected}(.|\n)*END_OF_INPUT"):
                set_vs_values.set_vs_values(PREP, value)
        self.assertFalse(os.path.exists(
            os.path.join(folder, PREP, "vs_values_content.json")))
        # Given in any order, written as the report shows them.
        self.assertEqual(common.read_json(set_vs_values.set_vs_values(
            PREP, {"values": VS_VALUES_CONTENT["values"][::-1]})), VS_VALUES_CONTENT)


if __name__ == "__main__":
    unittest.main()
