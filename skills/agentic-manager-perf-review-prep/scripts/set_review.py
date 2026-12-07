"""Records what a review of a prep's report found in its review_content.json: each problem with the section it is in.

The findings are checked before anything is written, by the rule the final
check applies. They are written whole each time, so a correction is one
more call with every finding.
"""
import argparse
import json
import os

from common import DATA, REVIEW_CONTENT, WORDS, prep_dir, read_json, review_content_problems, stdin_json, write_prep_file

INPUT = f"""Input, on stdin: what the review found, such as:

  python3 set_review.py --prep Jane-Doe_26-11-10 <<'END_OF_INPUT'
  {{"findings": [
    {{"section": "work-impact",
     "finding": "Billing migration's impact line says every team moved off the old system; G3 and PROJ-1 show only the payments team did."}}]}}
  END_OF_INPUT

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
    data = read_json(os.path.join(prep_dir(prep), DATA))
    if problems := review_content_problems(value, data):
        raise SystemExit("; ".join(problems) + "\n\n" + INPUT)
    return write_prep_file(prep, REVIEW_CONTENT, value)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Record what the review of the prep's report found in its review_content.json.",
        epilog=INPUT, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prep", required=True,
                        help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")
    args = parser.parse_args(argv)
    value = stdin_json(INPUT)
    print(json.dumps(
        {"path": set_review(args.prep, value)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
