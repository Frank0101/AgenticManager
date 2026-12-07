"""Records the recaps of the observations in a prep's observations_content.json, which the report shows above each table: the context, what is going well and what to improve, each with the self-reflection's points it uses.

The recaps are checked against data.json, the tables they recap, before
anything is written, by the rule the final check applies, so a recap of an
empty table, or one that runs too long, is refused while it is being
written, not at the end. It is written whole each time, so a correction is
one more call with every recap.
"""
import argparse
import json
import os

from common import OBSERVATIONS_CONTENT, DATA, WORDS, observations_content_problems, prep_dir, read_json, stdin_json, write_prep_file

INPUT = f"""Input, on stdin: the recaps, such as:

  python3 set_observations.py --prep Jane-Doe_26-11-10 <<'END_OF_INPUT'
  {{"context": {{"recap": "A paragraph.", "self": []}},
   "going_well": {{"recap": "A few paragraphs.", "self": ["S-G1"]}},
   "to_improve": {{"recap": "A few paragraphs.", "self": []}}}}
  END_OF_INPUT

  context      the recap of the context, about {WORDS["context"]} words, naming
               no company value
  going_well   the recap of what is going well, about {WORDS["recap"]} words
  to_improve   the recap of what to improve, about {WORDS["recap"]} words

Each part is {{recap, self}}: its recap, "" exactly when its table holds no
point, naming no point's id, and self, the ids of the self-reflection's points
the recap uses, each once, [] when it uses none.

Prints one line of JSON: path, observations_content.json's path."""


def set_observations(prep, value):
    """Write `value`, the recaps, to the prep `prep`'s observations_content.json,
    after checking them against its data.json; returns the file's path.
    Exits, writing nothing, with every problem."""
    data = read_json(os.path.join(prep_dir(prep), DATA))
    if problems := observations_content_problems(value, data):
        raise SystemExit("; ".join(problems) + "\n\n" + INPUT)
    return write_prep_file(prep, OBSERVATIONS_CONTENT, value)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Record the recap of each table of observations in the prep's observations_content.json.",
        epilog=INPUT, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prep", required=True,
                        help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")
    args = parser.parse_args(argv)
    value = stdin_json(INPUT)
    print(json.dumps({"path": set_observations(
        args.prep, value)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
