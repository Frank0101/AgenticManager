"""Unit tests for skills/agentic-manager-perf-review-prep/scripts/set_review.py.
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
import set_review  # noqa: E402
sys.path.insert(0, TEST_DIR)
from prep_fixture import PREP, REVIEW_CONTENT, temp_output, write_prep  # noqa: E402


class SetReviewTest(unittest.TestCase):
    def test_set_review(self):
        # Written once each finding names a section an agent wrote; refused,
        # writing nothing, with every problem.
        folder = temp_output(self)
        write_prep(folder, report=False)
        with self.assertRaisesRegex(SystemExit, "section must be one of(.|\n)*END_OF_INPUT"):
            set_review.set_review(
                PREP, {"findings": [{"section": "github", "finding": "Wrong."}]})
        self.assertFalse(os.path.exists(
            os.path.join(folder, PREP, common.REVIEW_CONTENT)))
        self.assertEqual(common.read_json(
            set_review.set_review(PREP, REVIEW_CONTENT)), REVIEW_CONTENT)


if __name__ == "__main__":
    unittest.main()
