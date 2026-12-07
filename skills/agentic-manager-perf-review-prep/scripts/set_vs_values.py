"""Records the line on each company value in a prep's vs_values_content.json, which the report shows in VS Values: its dot and a sentence on how the person shows the value, with the points it rests on.

The lines are checked against data.json, the company values and the points
they cite, before anything is written, by the rule the final check
applies, so a value left out or a line that runs too long is refused while
it is being written, not at the end; the script orders them, as an order is
no judgement. They are written whole each time, so a correction is one more
call with every line.
"""
import argparse
import json
import os

from common import (DATA, VS_VALUES_CONTENT, WORDS, prep_dir, read_json, stdin_json, vs_values_content_problems, vs_values_order,
                    write_prep_file)

INPUT = f"""Input, on stdin: a line for each company value, such as:

  python3 set_vs_values.py --prep Jane-Doe_26-11-10 <<'END_OF_INPUT'
  {{"values": [
    {{"value": "Ownership", "dot": "green",
     "line": "Owned the billing migration end to end, though delays were flagged late.",
     "evidence": ["G1", "G2", "I3"]}},
    {{"value": "Teamwork", "dot": "black",
     "line": "Explained an outage to the teams around them, too little to judge.",
     "evidence": ["G3"]}}]}}
  END_OF_INPUT

  values       a line for each company value, each once, in any order: the
               script orders them by dot, then by how many points they cite,
               each:
    value      the value's name, as the brief gives it
    dot        green, red or black
    line       one sentence of about {WORDS["vs_value"]} words on how the person
               shows the value, naming no id
    evidence   the points it rests on, each once: the period's points of going
               well and to improve, such as G1 or I2, at least one for a green
               or red line, and the self-reflection's, such as S-G1, only
               beside one of them

Prints one line of JSON: path, vs_values_content.json's path."""


def set_vs_values(prep, value):
    """Write `value`, the line on each company value, to the prep `prep`'s
    vs_values_content.json, ordered by vs_values_order(), after checking it
    against its data.json; returns the file's path. Exits, writing nothing, with every problem."""
    data = read_json(os.path.join(prep_dir(prep), DATA))
    if problems := vs_values_content_problems(value, data, ordered=False):
        raise SystemExit("; ".join(problems) + "\n\n" + INPUT)
    return write_prep_file(prep, VS_VALUES_CONTENT, {"values": vs_values_order(value["values"])})


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Record the line on each company value in the prep's vs_values_content.json.",
        epilog=INPUT, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prep", required=True,
                        help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")
    args = parser.parse_args(argv)
    value = stdin_json(INPUT)
    print(json.dumps({"path": set_vs_values(
        args.prep, value)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
