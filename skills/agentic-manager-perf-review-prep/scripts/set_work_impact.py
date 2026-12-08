"""Records the account of a prep's person's work and its impact in its work_impact_content.json, which the report shows after VS Values: a paragraph for each initiative of the period, then the earlier work.

It is checked against data.json, every point and item it cites, before
anything is written, by the rule the final check applies, so a citation
that isn't there, or a paragraph that runs too long, is refused while it is
being written, not at the end. The initiatives are ordered here, most
recent first by their evidence, so the order is the script's, never the
agent's. It is written whole each time, so a correction is one more call
with every initiative and the earlier work.
"""
from functools import partial

from common import (EXAMPLE_PREP, MAX_EARLIER_BULLETS, WORDS, WORK_IMPACT_CONTENT, by_recency, content_main,
                    here_document, record_content, work_evidence, work_impact_content_problems)

EXAMPLE = """\
{"initiatives": [
  {"title": "Billing migration",
   "impact": "One line on the initiative's impact: what it is for, its value, and what changed.",
   "paragraph": "One paragraph on the person's part in it: what they did and how it went.",
   "evidence": ["G3", "PROJ-1", "acme/billing#1", "https://www.notion.so/billing-plan"]}],
 "earlier": [
  {"text": "Built the first billing service, credited for a smooth launch.",
   "evidence": ["P-G1", "S-G2"]}]}"""

INPUT = f"""Input, on stdin: the initiatives, in any order, and the earlier work, such as:

{here_document(f"python3 set_work_impact.py --prep {EXAMPLE_PREP}", EXAMPLE, "  ")}

  initiatives   at least one, each:
    title       the initiative's name, short, each its own
    impact      the initiative's impact: what it is for, its value and what
                changed because of it, not the person's part, one line of
                about {WORDS["work_impact_line"]} words, naming no id
    paragraph   the person's own part in it, what they did and how it went
                as the points put it, about {WORDS["work_impact"]} words, fewer when
                the evidence is thin, naming no id
    evidence    what it rests on, each once, at least one: a point by its id,
                a period one, such as G3, or the previous feedback's or the
                self-reflection's, such as P-G1 or S-G1, a Jira issue or epic
                by its key, such as PROJ-1, a pull request by its repository
                and number, such as acme/billing#1, or a Notion page by its
                link; at least one of the period's

  earlier       [] with no previous feedback; else up to {MAX_EARLIER_BULLETS}, each:
    text        the earlier work, as the previous feedback says it, a sentence
                of about {WORDS["earlier_work"]} words, naming no id
    evidence    the points it rests on, each once: a previous feedback's
                point, such as P-G1, at least, and the self-reflection's, such
                as S-G2, for detail

The initiatives are recorded most recent first, by their evidence's latest day.

Prints one line of JSON: path, work_impact_content.json's path."""


def set_work_impact(prep, value):
    """Write `value`, the initiatives and the earlier work, to the prep `prep`'s
    work_impact_content.json, most recent first, after checking them against
    its data.json; returns the file's path. Exits, writing nothing, with every
    problem."""
    return record_content(prep, WORK_IMPACT_CONTENT, value, partial(work_impact_content_problems, ordered=False), INPUT,
                          lambda value, data: {"initiatives": by_recency(value["initiatives"], work_evidence(data)),
                                               "earlier": value["earlier"]})


def main(argv=None):
    content_main("Record the account of the person's work and its impact, in the period and earlier, in the "
                 "prep's work_impact_content.json.",
                 INPUT, set_work_impact, argv)


if __name__ == "__main__":
    main()
