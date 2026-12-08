"""Records what a review of a prep's report found in its review_content.json: each problem with the section it is in.

The findings are checked before anything is written, by the rule the final
check applies. They are written whole each time, so a correction is one
more call with every finding.
"""
from common import (EXAMPLE_PREP, REVIEW_CONTENT, WORDS, content_main, here_document, record_content,
                    review_content_problems)

EXAMPLE = """\
{"findings": [
  {"section": "work-impact",
   "finding": "Billing migration's impact line says every team moved off the old system; G3 and PROJ-1 show only the payments team did."}]}"""

INPUT = f"""Input, on stdin: what the review found, such as:

{here_document(f"python3 set_review.py --prep {EXAMPLE_PREP}", EXAMPLE, "  ")}

  findings     each problem found, [] when there is none:
    section    the task of the section it is in: observations, step-change,
               vs-values or work-impact
    finding    what is wrong and what the evidence shows, about {WORDS["finding"]}
               words

Prints one line of JSON: path, review_content.json's path."""


def set_review(prep, value):
    """Write `value`, what the review found, to the prep `prep`'s
    review_content.json, after checking it against its data.json; returns
    the file's path. Exits, writing nothing, with every problem."""
    return record_content(prep, REVIEW_CONTENT, value, review_content_problems, INPUT)


def main(argv=None):
    content_main("Record what the review of the prep's report found in its review_content.json.",
                 INPUT, set_review, argv)


if __name__ == "__main__":
    main()
