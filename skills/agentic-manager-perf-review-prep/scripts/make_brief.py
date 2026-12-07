"""Writes a prep's four briefs from data.json, and builds the review's: observations_brief.json, what the agent reads to write observations_content.json, its recap of the context, what is going well and what to improve, step_change_brief.json, what it reads to write step_change_content.json, the step change from the previous feedback, vs_values_brief.json, what it reads to write vs_values_content.json, a line on each company value, and work_impact_brief.json, what it reads to write work_impact_content.json, the person's work and its impact, in the period and earlier, and review_brief.json, what the reviewer reads, every agent's answer and what it cites.

Like the report, each is a view of data.json, and holds only what its task
needs. The recaps need the values, which a recap may name, the work's main
focus, a measure of volume, not impact, as the tables order points by day,
and the self-reflection's ids, to cite what they use. VS Values needs the
values' meanings, the points' ids and the self-reflection's with its
values. The step change and the work cite points by id, the work the two
feedbacks' too.
"""
import argparse
import json
import os

from common import (WORK_IMPACT_TASK, work_evidence, VS_VALUES_BRIEF, OBSERVATIONS_BRIEF, DATA, OBSERVATION_HEADINGS, OBSERVATION_SOURCES, PERSON, STEP_CHANGE_BRIEF,
                    VALUED_PARTS, WORK_IMPACT_BRIEF, prep_dir, read_json,
                    write_prep_file)

# Each item of the work in the work and its impact's brief is one line, its
# key, title, status for an issue, and day, and an epic or repository named
# once over its items: a person can have well over a thousand, and the link
# each would repeat is made from its key, which is how the agent cites and
# opens it, so the brief lists every one of them in about half the room.
ITEM_SEPARATOR = " · "


def write_briefs(prep):
    """Write the prep `prep`'s observations_brief.json, step_change_brief.json,
    vs_values_brief.json and work_impact_brief.json from its person.json and
    data.json; returns their paths, in that order, the report's."""
    folder = prep_dir(prep)
    person, data = (read_json(os.path.join(folder, name))
                    for name in (PERSON, DATA))
    return [write_prep_file(prep, OBSERVATIONS_BRIEF, build_brief(person, data)),
            write_prep_file(prep, STEP_CHANGE_BRIEF,
                            build_step_change_brief(person, data)),
            write_prep_file(prep, VS_VALUES_BRIEF,
                            build_vs_values_brief(person, data)),
            write_prep_file(prep, WORK_IMPACT_BRIEF,
                            build_work_impact_brief(person, data))]


def build_brief(person, data):
    """The brief of the observations' recaps, from `person`, person.json, and
    `data`, data.json: the person, the company's values, each with its
    meaning, focus, the main focus of their pull requests and
    of their resolved issues, each entry with its share, each table's
    points by period_entries(), without their ids, which no recap cites, and
    self, the self-reflection's points by feedback_entries(), with theirs,
    which a recap cites."""
    return {"person": person["person"], "values": data["values"],
            "focus": {"github": [{"repo": entry["repo"], "prs": entry["prs"], "share": entry["share"]}
                                 for entry in data["github"]["focus"]],
                      "jira": [{"key": entry["key"], "title": entry["title"], "issues": entry["issues"],
                                "share": entry["share"]} for entry in data["jira"]["focus"]]},
            **{part: [{key: value for key, value in entry.items() if key != "id"} for entry in entries]
               for part, entries in period_entries(data["observations"]).items()},
            "self": feedback_entries(data["self"])}


def build_vs_values_brief(person, data):
    """The brief of VS Values, from `person`, person.json, and `data`,
    data.json: the person, the company's values, each with its meaning, the
    points of going well and to improve by period_entries(),
    with their ids, which a line cites, and self, the self-reflection's
    points of the two, each {id, point, values}, or null when it has none."""
    entries = period_entries(data["observations"])
    return {"person": person["person"], "values": data["values"], **{part: entries[part] for part in VALUED_PARTS},
            "self": None if data["self"] is None else {part: data["self"][part] for part in VALUED_PARTS}}


def build_step_change_brief(person, data):
    """The brief of the step change, from `person`, person.json, and `data`,
    data.json: the person, each table's points by period_entries(), with
    their ids, and previous, data.json's previous feedback, its points with
    their ids, or null when it has none."""
    return {"person": person["person"], **period_entries(data["observations"]), "previous": data["previous"]}


def build_work_impact_brief(person, data):
    """The brief of the work and its impact, from `person`, person.json, and
    `data`, data.json: the person; epics, the Jira issues they created or
    resolved by epic, those with none as one more group, its key null, each
    issue a line of its key, title, status and day; pull_requests, theirs by
    repository, each a line of its number, title and day; each group by
    work_groups(); and notion, the pages they created, each {title, url,
    path, date}, the last day of the range it was found in, the most recent
    first; then each
    table's points by period_entries(), with their ids; and previous and
    self, the previous feedback's and the self-reflection's points by
    feedback_entries()."""
    issues = {issue["url"]: issue for issue in (
        *data["jira"]["created"], *data["jira"]["resolved"])}
    prs = {pr["url"]: pr for pr in (
        *data["github"]["opened"], *data["github"]["merged"])}
    pages = sorted(({"title": page["title"], "url": page["url"], "path": page["path"],
                     "date": page["between"][1]} for page in data["notion"]["created"]),
                   key=lambda page: page["date"], reverse=True)
    return {"person": person["person"],
            "epics": [{"key": key, "title": title, "issues": lines}
                      for (key, title), lines in work_groups(
                          issues.values(),
                          lambda issue: (
                              issue["epic"]["key"], issue["epic"]["title"])
                          if issue["epic"] else (None, None),
                          lambda issue: (issue["key"], issue["title"], issue["status"], issue["date"]))],
            "pull_requests": [{"repo": repo, "prs": lines}
                              for repo, lines in work_groups(
                                  prs.values(), lambda pr: pr["repo"],
                                  lambda pr: (f'#{pr["number"]}', pr["title"], pr["date"]))],
            "notion": pages, **period_entries(data["observations"]),
            "previous": feedback_entries(data["previous"]), "self": feedback_entries(data["self"])}


def build_review_brief(person, data, contents):
    """The brief of the review, from `person`, person.json, `data`, data.json,
    and `contents`, what each step 6 agent wrote, by its task, in the order
    the report shows them: the person; sections, each agent's answer, null
    for a step change with nothing to compare; the period's points by
    period_entries(), with their ids; previous and self, the two feedbacks'
    points by feedback_entries(); and items, each work item an initiative
    cites, by its key or link, {kind, title, link}, so every id an answer
    names is in the brief."""
    index = work_evidence(data)
    cited = dict.fromkeys(item for initiative in contents[WORK_IMPACT_TASK]["initiatives"]
                          for item in initiative["evidence"] if index[item]["kind"] != "point")
    return {"person": person["person"], "sections": contents, **period_entries(data["observations"]),
            "previous": feedback_entries(data["previous"]), "self": feedback_entries(data["self"]),
            "items": {key: {name: index[key][name] for name in ("kind", "title", "link")} for key in cited}}


def feedback_entries(feedback):
    """{part: points}: `feedback`, data.json's previous feedback or
    self-reflection, each point {id, point}, or null when it has none."""
    return None if feedback is None else {part: [{"id": point["id"], "point": point["point"]} for point in points]
                                          for part, points in feedback.items()}


def work_groups(items, group_of, cells):
    """[(group, lines)]: `items`, each once, by `group_of`, each group's
    items the most recent first, each a line of its `cells` joined by
    ITEM_SEPARATOR; the groups by their latest item, the most recent first."""
    groups = {}
    for item in sorted(items, key=lambda item: item["date"], reverse=True):
        groups.setdefault(group_of(item), []).append(
            ITEM_SEPARATOR.join(str(cell or "") for cell in cells(item)))
    return list(groups.items())


def period_entries(observations):
    """{part: points}: for each part of OBSERVATION_HEADINGS, the points of
    its table in `observations`, data.json's, in its order, each {id, point,
    values, source, when}: in VALUED_PARTS the values it names, none in
    context, which names none; its source as the report names it, and when
    it was seen, its latest evidence's day, null when none is dated, as with
    the feedbacks."""
    return {part: [{"id": point["id"], "point": point["point"],
                    **({"values": point["values"]} if part in VALUED_PARTS else {}),
                    "source": OBSERVATION_SOURCES[point["source"]], "when": point["date"]}
                   for point in observations[part]]
            for part in OBSERVATION_HEADINGS}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Write the prep's briefs from data.json: observations_brief.json, the points of each table of "
        "observations, context, going well and to improve, with the self-reflection's points, which the agent recaps in observations_content.json, "
        "step_change_brief.json, those points with their ids and the previous feedback, which it compares in "
        "step_change_content.json, vs_values_brief.json, the company values with the points of going well and to "
        "improve and the self-reflection's, which it weighs in vs_values_content.json, and work_impact_brief.json, the person's work by epic, repository and page, "
        "with those points, the previous feedback's and the self-reflection's, from which it writes "
        "work_impact_content.json, the work in the period and earlier.",
        epilog="Prints one line of JSON: briefs, the four briefs' paths.")
    parser.add_argument("--prep", required=True,
                        help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")
    args = parser.parse_args(argv)
    print(json.dumps({"briefs": write_briefs(args.prep)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
