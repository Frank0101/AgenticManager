"""Records the line on each company value in a prep's vs_values_content.json, which the report shows in VS Values: its dot and a sentence on how the person shows the value, with the points it rests on.

The lines are checked against data.json, the company values and the points
they cite, before anything is written, by the rule the final check
applies, so a value left out or a line that runs too long is refused while
it is being written, not at the end; the script orders them, as an order is
no judgement. They are written whole each time, so a correction is one more
call with every line.
"""
from functools import partial

from common import (EXAMPLE_PREP, VS_VALUES_CONTENT, WORDS, content_main, here_document, record_content,
                    vs_values_content_problems, vs_values_order)

EXAMPLE = """\
{"values": [
  {"value": "Ownership", "dot": "green",
   "line": "Owned the billing migration end to end, though delays were flagged late.",
   "evidence": ["G1", "G2", "I3"]},
  {"value": "Teamwork", "dot": "black",
   "line": "Explained an outage to the teams around them, too little to judge.",
   "evidence": ["G3"]}]}"""

INPUT = f"""Input, on stdin: a line for each company value, such as:

{here_document(f"python3 set_vs_values.py --prep {EXAMPLE_PREP}", EXAMPLE, "  ")}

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
    return record_content(prep, VS_VALUES_CONTENT, value, partial(vs_values_content_problems, ordered=False), INPUT,
                          lambda value, _: {"values": vs_values_order(value["values"])})


def main(argv=None):
    content_main("Record the line on each company value in the prep's vs_values_content.json.",
                 INPUT, set_vs_values, argv)


if __name__ == "__main__":
    main()
