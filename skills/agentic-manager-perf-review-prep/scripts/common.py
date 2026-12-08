"""What the skill's scripts share: the prep folder's name and the closed set of
files it holds, how to find a prep's folder, the person a prep is for, the
review's period and its days and months, who the person is in each source,
the parts every summary has, the current manager feedback, the period's other
feedback, the previous feedback, the self-reflection, the manager's notes, the person's work in Jira, GitHub and
Notion, their Slack messages, and the report's constants and how it writes a
figure. The rules of each file are one function, applied when it is written
and by the final check, so the two can't differ. Scripts import the shared
library's names from here, so they don't depend on the order of their imports.
"""
from datetime import date
import argparse
import json
from urllib.parse import quote
import os
import re
import sys

# The agentic-manager-utils-lib skill, installed next to this one.
LIB_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                       "..", "..", "agentic-manager-utils-lib")
sys.path.insert(0, LIB_DIR)
from agentic_manager.commands import here_document, library_command, script_command, stdin_json  # noqa: E402,F401
from agentic_manager.config import company_setting  # noqa: E402,F401
from agentic_manager.json_path import is_number  # noqa: E402,F401
from agentic_manager.failures import stops_on_failure  # noqa: E402,F401
from agentic_manager.github import authored_searches, commit_authors, gh_orgs, profile_name, dated_query, pull_search_url, require_gh, search_pulls, selection  # noqa: E402,F401
from agentic_manager.jira import JiraClient, browse_url, is_sub_task, plain_text, project_of, search_url as jira_search_url  # noqa: E402,F401
from agentic_manager.logseq import descendants, graph_path, journal_day, links, notes, page_aliases, page_title, parse_blocks  # noqa: E402,F401
from agentic_manager.output_file import json_text, read_json, write_output_file, write_output_json, write_run_json  # noqa: E402,F401
from agentic_manager.protocol import fill as fill_protocol  # noqa: E402,F401
from agentic_manager.output_folder import CHARTS_DIR, RAW_DIR, clear_folder, folder_problem, new_run, run_document, run_folder, work_folder  # noqa: E402,F401
from agentic_manager.period import add_period_arguments, calendar_weeks, calendar_week, day_ranges, days_between, is_day, months_of, period_problem, shown  # noqa: E402,F401
from agentic_manager.tasks import submit_section, task_line, write_task as write_task_file  # noqa: E402,F401
from agentic_manager.svg import GRID, SURFACE, INK, MUTED, arc_segment, esc, legend, nice_step, svg, text, text_width  # noqa: E402,F401
from agentic_manager.text import CHART_IMAGE, ai_marked, chart_image, html_table, as_name, number, plural, word_count  # noqa: E402,F401

# How to write a point and pick its values, with their examples, lives in the
# protocol's shared part _point.md, the one place for them: the notes' and Slack's tasks
# fill it in, and rules.py prints it for the agent.
PROTOCOL = os.path.join(os.path.dirname(
    os.path.realpath(__file__)), "..", "protocol")

# The skill's output folder, and a prep folder's files in it: the person the
# manager confirmed, which every later step reads rather than being told again.
FOLDER_NAME = "perf-review-preps"
# The prep a help's command to copy names.
EXAMPLE_PREP = "Jane-Doe_26-11-10"
PERSON = "person.json"
# The person's fields: the person as the manager named them, the name every
# message to the manager and every summary uses; the period's first and last
# days, as YYYY-MM-DD; and who the person is in each source the skill reads,
# as the manager confirmed. How the period reads is worked out from them
# wherever it is shown, never stored.
PERSON_FIELDS = ("person", "start", "end", "sources")
# The last day the manager's notes were read to, set only when a change to a
# finished prep reads them up to today, as notes written after the period,
# such as before a calibration, still speak of it; without it, the notes are
# the period's, as everything else.
NOTES_END = "notes_end"
# Who the person is in each source, by the fields each records: an account's
# id and the name it gives, or in the vault the links about the person, their
# tag and the pages about them, such as [[Jane]] and [[Jane Promotion]], whose
# aliases count too. A field is a text, or, in LIST_FIELDS, a list of texts.
# The Jira account is confirmed with the period and read from Jira by its id;
# its email finds the person in the other sources, so it can't be missing.
# The others are confirmed once it is there. The person is in every source: a
# review drawn from some of them would read as one where the person did
# nothing in the others.
JIRA_SOURCE = "jira-api"
ACCOUNT = ("id", "name")
SOURCES = {JIRA_SOURCE: ("id", "name", "email"), "github-cli": ACCOUNT, "notion-mcp": ACCOUNT,
           "slack-mcp": ACCOUNT, "logseq-fs": ("links",)}
LIST_FIELDS = {"links"}
# Every summary the skill records, of the current manager feedback, the other
# and the previous feedback, the self-reflection, the notes or Slack, has the same parts, so each reads, and is
# compared with the evidence, the same way: each a list of points in the agent's words, a part
# with nothing to say left empty. A point is a sentence; only one far longer
# is refused, as a length is room, not a quota. A point that is good also names
# every company value it clearly shows, and one to improve every value it
# calls for, up to MAX_VALUES, the most first, or none when none fits: one
# value per point would let the most common one, such as delivery, hide the
# others. The points keep their values, which VS Values weighs; a context
# point is neither, so it names none.
SUMMARY_PARTS = {"going_well": "what is going well or exceeding",
                 "to_improve": "what are improvement or stretch areas, including what they should achieve next",
                 "context": "facts the review must take into account, such as a long absence, a change of "
                 "role or support they need"}
VALUED_PARTS = ("going_well", "to_improve")
# A point is written to up to POINT_WORDS words; only one of more than
# MAX_POINT_WORDS, a margin the agent never sees, is refused, as an agent
# told a ceiling writes up to it.
POINT_WORDS = 30
MAX_POINT_WORDS = 40
MAX_VALUES = 2
# A description of a conversation a reader lists is told DESCRIPTION_WORDS, and
# only one of more than MAX_DESCRIPTION_WORDS, a margin the agent never
# sees, is refused, as points are: it carries more than a point does.
DESCRIPTION_WORDS = 50
MAX_DESCRIPTION_WORDS = 65
# The limits the protocol's point rules give, filled from the above.
POINT_LIMITS = {"point_words": POINT_WORDS, "max_values": MAX_VALUES}
VALUES = "values"
# A point's evidence links: a Slack message's address, or a note's file by
# its absolute path, which the report links relative to its own folder, by
# link_href().
WEB_LINK = "https://"
# What the manager gives is one text each, summarised in the
# same parts the same way, so only its file tells them apart: their current
# feedback on the person; the other feedback the person got
# in the period, such as OKRs, feedback from other people or kudos, read with judgment, never
# tracked as commitments; the previous feedback, usually the previous
# official review, which the period is compared with; and the person's
# self-reflection on the period. A text may say nothing of the person, or not
# be there yet, so a summary may have no points.
MANAGER_FEEDBACK = "manager_feedback.json"
OTHER_FEEDBACK = "other_feedback.json"
PREVIOUS_FEEDBACK = "previous_feedback.json"
SELF_FEEDBACK = "self_feedback.json"
FEEDBACK_FILES = {"manager": MANAGER_FEEDBACK, "other": OTHER_FEEDBACK,
                  "previous": PREVIOUS_FEEDBACK, "self": SELF_FEEDBACK}
# What each is called, as the manager is asked for it, in the report and in
# every problem.
FEEDBACK_NAMES = {"manager": "current manager feedback",
                  "other": "other feedback", "previous": "previous feedback", "self": "self-reflection"}
# The manager's own notes on the person in their vault: from the journals of
# the days notes_days() gives, what they noticed, each point with the days it was seen on and
# the notes' files, a pattern one point with all of them; from the person's
# pages, only context, which has no date. Read by one subagent.
NOTES = "notes.json"
# The person's work in the period, in Jira, GitHub and Notion. Each source's
# script writes what it gathered to its raw file, _raw/<source>.json: Jira's
# issues and GitHub's pull requests as their APIs return them, with the
# period and the searches that found them, so whose each item is, and why it
# is there, can be checked again without searching again; Notion's searches,
# which only the agent reaches, with their results as returned. build_data.py
# builds data.json from them, the one model the report reads: each item, with
# its title, date and link, built here, and every fact worked out from them.
DATA = "data.json"
WORK_LISTS = {"jira": ("created", "resolved"), "github": (
    "opened", "merged"), "notion": ("created",)}
# What a raw file holds beside its lists: the period and, for each list, the
# search that found it, Jira's JQL or GitHub's query on github.com, whose
# org: terms are alternatives; and Jira's story points fields, every one the
# site has, as projects may estimate in different ones, an issue's points the
# first of them it has.
RAW_FIELDS = {"jira": ("start", "end", "base_url", "points_fields", "created_jql", "resolved_jql", "parents"),
              "github": ("start", "end", "orgs", "opened_query", "merged_query"), "notion": ()}
# The fields of a raw item data.json is built from, a pull request's size
# included, and those kept only to check whose it is: Jira's assignee,
# reporter and updated, GitHub's author and updatedAt. A parent, which Jira leaves out when an issue has none,
# needs its own.
RAW_ITEM_FIELDS = {"jira": ("key", "fields.summary", "fields.issuetype.name", "fields.status.name",
                            "fields.created", "fields.resolutiondate", "fields.assignee",
                            "fields.reporter", "fields.updated"),
                   "github": ("number", "title", "repository.nameWithOwner", "url", "createdAt", "mergedAt",
                              "additions", "deletions", "changedFiles", "author.login", "updatedAt")}
PARENT_FIELDS = ("key", "fields.summary", "fields.issuetype.name")
# Notion's search filters by creation date but returns only the last edit's,
# so a created page is dated by the range of the search that found it,
# `between`, a calendar week at most; `path` is where it sits. A search
# returns at most NOTION_LIMIT results, rows included, and no next page, so
# a full one is searched again in shorter ranges; a single day can't be
# split, so one still full keeps what it found. A database's rows aren't
# pages of their own.
NOTION_LIMIT = 50
# The share of the resolved issues the main focus covers.
FOCUS_SHARE = 0.8
# The most epics, or repositories, the charts give a colour of their own:
# those holding the most work, the rest drawn together as others, so a
# legend stays readable and no two share a colour.
MAX_GROUPS = 9
# A merged pull request's size is the lines it changed, which tell a large
# change from a small one better than files, which a rename moves by the
# hundred; their distribution is counted on a log scale, as sizes run from a
# few lines to many thousands, in BINS_PER_DECADE bins for each power of
# ten: fewer would blur its shape, more make it ragged.
BINS_PER_DECADE = 4
# What the person's Slack messages show, read a month at a time by subagents and
# judged by another, every point with the days and links it rests on.
SLACK = "slack.json"
# The library's RAW_DIR holds what each source gave: the notes read and the
# conversations found, kept so a summary can be traced back to what it rests
# on, and the raw file of each source of the work. The
# report, <Person>_Review_Prep.md, is drawn from the files above, and
# CHARTS_DIR holds the charts it shows, each a view of data.json, as SVG.
REPORT_KIND = "Review_Prep.md"
# The Jira cells of the report, in order: each a fact's figure, linked to
# its search, with what it is made of, and below it its chart.
JIRA_CELLS = (("created", "jira_created_over_time.svg"), ("resolved", "jira_resolved_over_time.svg"),
              ("resolved_points", "jira_story_points.svg"))
# Each figure's heading, which its chart's axis repeats.
HEADINGS = {"created": "Issues created", "resolved": "Issues resolved", "resolved_points": "SP resolved",
            "opened": "PRs created", "merged": "PRs merged", "merged_lines": "PRs size"}
# The Notion section's heading of its table of the pages created.
PAGES_HEADING = "Pages created"
# The Observations section: under its heading, OBSERVATIONS_SUBTITLE, the
# script's, so not marked as the agent's, then each part, by its heading, in
# order, its points, the most recent first, folded under the agent's recap
# of them, with the self-reflection's points the recap cites after the
# undated ones: the self-reflection only adds detail to what the period's
# points show, so a reader sees which of its points the recap rests on, and
# no other. The recap and the table leave the company values out, which VS
# Values weighs from the values the points keep. Each point's
# source, by the summary file it comes from, as the report names it; and
# what a reading's reference names, by its source, beside the day it was
# seen on, or a page, which has no day, by its title.
OBSERVATION_HEADINGS = {"context": "Context", "going_well": "Going well",
                        "to_improve": "To improve"}
OBSERVATIONS_SUBTITLE = ("*What the current manager feedback, the period's other feedback, the manager's notes and "
                         "Slack show, with the detail the self-reflection adds.*")
OBSERVATION_SOURCES = {"manager": "Manager feedback", "other": "Other feedback",
                       "notes": "Manager's notes", "slack": "Slack"}
REFERENCE_NAMES = {"notes": "Journal", "slack": "Slack"}
PAGE_REFERENCE = "Page"
# VS Values, after the step change: a line for each company value, its dot
# and the agent's sentence on how the person shows it, from every point of
# going well and to improve that bears on it, the green first, then the red,
# then the black, there for completeness: a value where the good and the
# gaps balance, or with too little to judge; within a dot, the line citing
# the most points first. Each line's points fold under
# it, as the observations' tables do, in the order it cites them; a green or
# red line rests on at least one point of the period.
VS_VALUES_HEADING = "VS Values"
VS_VALUES_SUBTITLE = ("*How the period's points show each company value: 🟢 where the good prevails, 🔴 where what "
                      "is missing does, ⚫ where they balance or there is too little to judge.*")
DOTS = {"green": "🟢", "red": "🔴", "black": "⚫"}
VS_VALUES_TASK = "vs-values"
VS_VALUES_SHAPE = ('{"values": [{"value": "...", "dot": "green", "line": "...", "evidence": ["G2", "I1", "S-G1", ...]}, '
                   '...]}')
VS_VALUE_FIELDS = ("value", "dot", "line", "evidence")
# The summaries recorded for a prep, by name: the four feedbacks and the
# notes' and Slack's summaries.
SUMMARY_FILES = {**FEEDBACK_FILES, "notes": NOTES, "slack": SLACK}
# Every point of the period, the previous feedback and the self-reflection
# has an id, by its part and its place in the table's order, the two
# feedbacks' prefixed, such as G1, P-I2 and S-G3: the step change and the
# work cite them, so they name a point the report then shows as the tables
# do, never a text the agent retyped.
POINT_IDS = {"going_well": "G", "to_improve": "I", "context": "C"}
PREVIOUS_ID = "P-"
SELF_ID = "S-"
# How the report names the two feedbacks' points: the work cites both, the
# observations and VS Values the self-reflection's.
CITED_FEEDBACKS = {"previous": "Previous feedback", "self": "Self-reflection"}
# A point's id written in a text, which only the rows' evidence may hold: the
# report shows a cited point by its text, so an id in a summary means nothing.
POINT_ID_TEXT = re.compile(
    rf"\b(?:{PREVIOUS_ID}|{SELF_ID})?[{''.join(POINT_IDS.values())}]\d+\b")
# The step change: how the period compares with the previous feedback,
# the baseline, a point of it to a row, each change one of STEP_CHANGES, in
# the report's order, with its label. A to-improve point of the previous feedback always
# has a row, as the manager needs to know where each stands; one the period
# no longer raises counts as improved, said as not raised again rather than
# as a proven change. A going-well point has one only when the period shows
# it held or worsened, and context only for a significant change: a context
# point of the previous feedback that changed, or, a row with no previous point, by the None
# key, a period context point the previous feedback didn't have, standing for itself.
STEP_CHANGE_HEADING = "Step change"
STEP_CHANGES = {"improved": "Improved", "still_to_improve": "Still to improve", "worsened": "Worsened",
                "held": "Held", "context_change": "Context changed", "new_context": "New context"}
STEP_CHANGE_PARTS = {"going_well": ("held", "worsened"), "to_improve": ("improved", "still_to_improve", "worsened"),
                     "context": ("context_change",), None: ("new_context",)}
STEP_CHANGE_ROW = ("previous_point", "change", "evidence")
# The agent's recap of each part of the observations, a text, and the
# self-reflection's points it cites, by their ids.
OBSERVATIONS_SHAPE = ('{"context": {"recap": "...", "self": []}, "going_well": {"recap": "...", "self": ["S-G1", ...]}, '
                      '"to_improve": {"recap": "...", "self": []}}')
OBSERVATIONS_FIELDS = ("recap", "self")
STEP_CHANGE_SHAPE = ('{"summary": "...", "rows": [{"previous_point": "P-I1", "change": "improved", '
                     '"evidence": ["I2", ...]}, ...]}')
NOT_RAISED = "Not raised again in the period"
# The step change with no previous feedback says so alone, and why, without
# its subtitle, which describes a step change that isn't there. A previous
# feedback with no points is as good as none.
STEP_CHANGE_NOT_APPLICABLE = "N/A: no previous feedback to compare with"
STEP_CHANGE_SUBTITLE = ("*How the period compares with the previous feedback: what improved, persisted, worsened "
                        "or held, and how the context changed.*")
STEP_CHANGE_TASK = "step-change"
# Work and impact, the section after VS Values: what the person
# worked on and with what impact, a paragraph for each initiative, the
# agent's to name and group, under its subtitle, the script's. Each
# initiative cites its evidence, a point by its id or an item of data.json: a
# Jira issue or epic by its key, a pull request by its repository and
# number, or a Notion page, which has no key, by its link; the report folds a table of it under each paragraph. The
# initiatives come most recent first, by the latest day of their evidence,
# undated last, worked out by the script, never the agent.
WORK_IMPACT_HEADING = "Work and impact"
WORK_IMPACT_SUBTITLE = "*What the person worked on, each initiative's impact and the person's part in it, the most recent first.*"
# The work and its impact's two parts, both one agent's, so the two never
# tell the same work twice: the period's initiatives, then, only with
# previous feedback, a short list of the earlier work, such as the first half
# of a year whose review looks back over all of it, as that feedback says it,
# its evidence one fold under the list. The self-reflection only adds detail:
# an initiative rests on something else too, and a bullet on the previous
# feedback.
WORK_PERIOD_HEADING = "In the period"
EARLIER_WORK_HEADING = "Earlier work"
MAX_EARLIER_BULLETS = 5
WORK_IMPACT_TASK = "work-impact"
OBSERVATIONS_TASK = "observations"
WORK_IMPACT_SHAPE = ('{"initiatives": [{"title": "...", "impact": "...", "paragraph": "...", '
                     '"evidence": ["G2", "S-G1", "PROJ-123", "acme/billing#12", "https://...", ...]}, ...], '
                     '"earlier": [{"text": "...", "evidence": ["P-G1", "S-G2", ...]}, ...]}')
WORK_IMPACT_FIELDS = ("title", "impact", "paragraph", "evidence")
# How the evidence table names each kind of item data.json holds.
WORK_KINDS = {"issue": "Jira", "epic": "Jira epic",
              "pr": "GitHub", "page": "Notion"}
# How the evidence table names a Notion page's link, which has no key.
NOTION_KEY = "Notion page"
# What the agents read, each made from data.json, and what they write: one
# recaps the observations, the context, going well and to improve, one
# writes the step change, one weighs the company values, and one the work
# and its impact, in the order the report shows them. Each text is
# about WORDS words, by what it is, fewer when there is little
# to say. An agent writes up to any
# number it is told and a little over a target, so it is told the target
# alone, in the protocol, the help and the error, and only more than
# MAX_WORDS, a margin it never sees, is refused.
OBSERVATIONS_BRIEF = "observations_brief.json"
STEP_CHANGE_BRIEF = "step_change_brief.json"
VS_VALUES_BRIEF = "vs_values_brief.json"
WORK_IMPACT_BRIEF = "work_impact_brief.json"
OBSERVATIONS_CONTENT = "observations_content.json"
STEP_CHANGE_CONTENT = "step_change_content.json"
VS_VALUES_CONTENT = "vs_values_content.json"
WORK_IMPACT_CONTENT = "work_impact_content.json"
WORDS = {"recap": 450, "context": 150, "vs_value": 30, "step_change": 150,
         "work_impact": 100, "work_impact_line": 30, "earlier_work": 30, "finding": 50}
MAX_WORDS = {"recap": 600, "context": 200, "vs_value": 40, "step_change": 200,
             "work_impact": 130, "work_impact_line": 40, "earlier_work": 40, "finding": 70}
# Once the report passes its checks, an agent that wrote none of it reviews
# what the agents wrote against the points and items they cite, and for
# what matters that no section says; the tasks of the sections it finds
# problems in are handed out again, once, each with what it found. Its
# brief and its findings stay in the prep, beside what they review.
REVIEW_TASK = "review"
REVIEW_BRIEF = "review_brief.json"
REVIEW_CONTENT = "review_content.json"
REVIEW_SHAPE = '{"findings": [{"section": "work-impact", "finding": "..."}, ...]}'
REVIEW_FIELDS = ("section", "finding")
# The chart of the resolved issues by epic, beside the main focus.
EPICS_CHART = "jira_epics.svg"
# The GitHub cells of the report, in order, as the Jira ones, and the chart
# of the merged pull requests by repository, beside their main focus.
GITHUB_CELLS = (("opened", "github_opened_over_time.svg"), ("merged", "github_merged_over_time.svg"),
                ("merged_lines", "github_pr_size.svg"))
REPOS_CHART = "github_repos.svg"
CHART_FILES = (*(chart for _, chart in JIRA_CELLS), EPICS_CHART, *(chart for _, chart in GITHUB_CELLS),
               REPOS_CHART)


def expected_files(prep, reviewed=False):
    """Every file the prep folder `prep` holds, and nothing else: the person,
    the period and who they are in each source, the current manager feedback on
    them, the period's other feedback, the previous feedback, the person's
    self-reflection, the manager's notes on
    them, what their Slack messages show, the report's data, the brief of
    its observations and the agent's recaps of them, the brief of the
    step change and the agent's step change, the brief of the company values
    and the agent's line for each, the brief of the work and its
    impact and the agent's account of it, the _raw folder of what each
    source gave, and the report with its _charts folder; once `reviewed`,
    the review's brief and its findings too."""
    return {PERSON, *FEEDBACK_FILES.values(), NOTES, SLACK, DATA, OBSERVATIONS_BRIEF, OBSERVATIONS_CONTENT, STEP_CHANGE_BRIEF, STEP_CHANGE_CONTENT, VS_VALUES_BRIEF, VS_VALUES_CONTENT,
            WORK_IMPACT_BRIEF, WORK_IMPACT_CONTENT, RAW_DIR, report_name(
                prep),
            CHARTS_DIR} | ({REVIEW_BRIEF, REVIEW_CONTENT} if reviewed else set())


def content_main(description, usage, record, argv=None):
    """Run a script that records what an agent wrote: it takes --prep and the
    value on stdin, as `usage` shows, calls record(prep, value) and prints
    {path}, the file written."""
    parser = argparse.ArgumentParser(description=description, epilog=usage,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_prep_argument(parser)
    args = parser.parse_args(argv)
    value = stdin_json(usage)
    print(json.dumps({"path": record(args.prep, value)}, ensure_ascii=False))


def record_content(prep, name, value, problems, usage, arrange=None):
    """Write `value`, what a step 6 agent or the review wrote, to the file
    `name` of the prep `prep`, once problems(value, data), with its
    data.json, finds none; when `arrange` is given, write arrange(value,
    data) instead, so a script sets the order no agent judges. Returns the
    file's path. Exits, writing nothing, with every problem and `usage`."""
    data = read_prep_file(prep, DATA)
    if found := problems(value, data):
        raise SystemExit("; ".join(found) + "\n\n" + usage)
    return write_prep_file(prep, name, arrange(value, data) if arrange else value)


def read_prep_file(prep, name):
    """The JSON file `name` of the prep folder `prep`."""
    return read_json(os.path.join(prep_dir(prep), name))


def write_prep_file(prep, name, value):
    """Writes `value` as indented JSON to the file `name` of the prep folder
    `prep`, through the shared writer; returns the file's path."""
    return write_run_json(FOLDER_NAME, prep, name, value)


def add_prep_argument(parser):
    """Add to `parser` the --prep argument every script of the skill takes:
    the prep's folder, by its name."""
    parser.add_argument("--prep", required=True,
                        help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")


def report_name(prep):
    """The file name of the prep `prep`'s report, <Person>_Review_Prep.md,
    from its folder's name, <Person>_<YY-MM-DD>."""
    return run_document(prep, REPORT_KIND, "prep", "Person")


def prep_dir(prep):
    """The absolute path of the prep folder `prep` inside the skill's output
    folder. Exits if `prep` isn't a prep folder name, <Person>_<YY-MM-DD>,
    would lead outside it or doesn't exist."""
    return run_folder(FOLDER_NAME, prep, "prep", "Person", "init_prep.py")


def previous_dir(prep):
    """The folder in the system's temporary folder that keeps the prep `prep`
    as it was before the last change to the finished prep, so the manager can
    go back to it."""
    return work_folder(FOLDER_NAME, prep, "previous")


def fetched(paths, root=""):
    """The fields to fetch for the fields at `paths`, such as
    "fields.status.name", that are under `root`, such as "fields.": each
    one's first name below it, once, in order."""
    return list(dict.fromkeys(path.removeprefix(root).split(".")[0] for path in paths if path.startswith(root)))


def write_raw_work(prep, source, raw, days, help=""):
    """Writes `raw`, what `source` gave, such as {"created": [...]} for
    "notion", to its raw file in the prep `prep`; returns the file's path.
    Exits, writing nothing, when `raw` breaks a rule, `days` the period's,
    with every problem and then `help`."""
    if problems := raw_work_problems(source, raw, days):
        raise SystemExit("; ".join(problems) + help)
    return write_prep_file(prep, f"{RAW_DIR}/{source}.json", raw)


def raw_work_problems(source, raw, days):
    """Why `raw` isn't the raw file of `source`, empty when it is: its
    RAW_FIELDS, for the period of `days`, and its lists, each item with its
    RAW_ITEM_FIELDS, or for Notion its searches by notion_searches_problems(),
    and following the rules of items_problems() once built."""
    fields = (*RAW_FIELDS[source], *WORK_LISTS[source])
    if not (isinstance(raw, dict) and sorted(raw) == sorted(fields)
            and all(isinstance(raw[name], list) for name in WORK_LISTS[source])):
        return [f"the {source} raw file must hold {', '.join(fields)}"]
    if "start" in raw and (raw["start"], raw["end"]) != (days[0], days[-1]):
        return [f"the {source} raw file is for {raw['start']} to {raw['end']}, not the period: run "
                "fetch_work.py again"]
    if source == "notion":
        problems = notion_searches_problems(raw["created"], days)
    else:
        problems = [f"the {source} raw file's {name}: {item!r:.80} lacks {missing}"
                    for name in WORK_LISTS[source] for item in raw[name]
                    if (missing := _raw_missing(source, item))]
    return problems or items_problems(source, work_items(source, raw), days)


def notion_searches_problems(searches, days):
    """Why `searches`, Notion's searches for created pages, aren't those of
    the period of `days`, empty when they are: each {start, end, results}, its
    results as the search returned them, each with its type, which tells a
    page from a database, and a page with its title and url; their
    ranges covering the period day by day, with no gap or overlap, each within
    a calendar week; none full but a single day, marked "full": true; and no
    page found by two of them."""
    if not all(isinstance(search, dict) and set(search) - {"full"} == {"start", "end", "results"}
               and search.get("full", True) is True and isinstance(search["results"], list)
               and all(isinstance(result, dict) for result in search["results"]) for search in searches):
        return ['each Notion search must be {"start", "end", "results": [...]}, its results as it returned them']
    if not all(isinstance(result.get("type"), str) and result["type"]
               for search in searches for result in search["results"]):
        # Without its type a page isn't counted, so it would go missing quietly.
        return ["each result of a Notion search must have its type, as the search gave it: pass the results "
                "unchanged, every field included"]
    searches = sorted(searches, key=lambda search: str(search["start"]))
    pages = [result for search in searches for result in search["results"]
             if is_notion_page(result)]
    if not all(isinstance(page.get(key), str) for page in pages for key in ("title", "url")):
        return ["each page a Notion search returned must have its title and url, as the search gave them"]
    try:
        covered = [day for search in searches for day in days_between(
            search["start"], search["end"])]
    except (TypeError, ValueError):
        return ["each Notion search's start and end must be days as YYYY-MM-DD"]
    problems = []
    if missing := [day for day in days if day not in covered]:
        problems.append(f"the Notion searches don't cover {day_ranges(missing)}: search those days, and add them "
                        "to the searches")
    if repeated := sorted({day for day in covered if covered.count(day) > 1 and day in days}):
        problems.append(
            f"the Notion searches overlap on {day_ranges(repeated)}: each day is in one search only")
    if beyond := sorted({day for day in covered if day not in days}):
        problems.append(
            f"the Notion searches go beyond the period, on {day_ranges(beyond)}")
    for search in searches:
        span = f"the Notion search of {search['start']} to {search['end']}"
        if date.fromisoformat(search["start"]).isocalendar()[:2] != date.fromisoformat(search["end"]).isocalendar()[:2]:
            problems.append(
                f"{span} spans more than a calendar week: search week by week, Monday to Sunday")
        if "full" in search and search["start"] != search["end"]:
            problems.append(f"{span} is full, which only a search of a single day may be: search that range "
                            "again in shorter ranges")
        elif "full" not in search and len(search["results"]) >= NOTION_LIMIT:
            problems.append(f"{span} returned {NOTION_LIMIT} results, the most it returns, so some may be "
                            "missing: search that range again in shorter ranges")
    urls = [page["url"] for page in pages]
    return problems + [f"{url} was found by two Notion searches, so the creation filter can't be trusted: "
                       "search again" for url in sorted(set(urls)) if urls.count(url) > 1]


def is_notion_page(result):
    """Whether `result`, as Notion's search returned it, is a page of its own:
    not a database, nor a database's row, which has a parent data source."""
    return result.get("type") == "page" and not result.get("parent_data_source_url")


def _raw_missing(source, item):
    """The first of the RAW_ITEM_FIELDS of `source` that `item` lacks, such as
    "fields.status.name", a Jira issue's parent's included, or None."""
    missing = _missing(item, RAW_ITEM_FIELDS[source])
    if missing or source != "jira" or not item["fields"].get("parent"):
        return missing
    parent = _missing(item["fields"]["parent"], PARENT_FIELDS)
    return parent and f"fields.parent.{parent}"


def _missing(item, paths):
    """The first of `paths`, dotted keys such as "fields.status.name", that
    `item` doesn't hold, a value of null included, or None."""
    for path in paths:
        value = item
        for key in path.split("."):
            if not (isinstance(value, dict) and key in value):
                return path
            value = value[key]
    return None


def read_raw_work(prep):
    """{source: raw}: every source's raw file of the prep `prep`, or None
    while one is missing."""
    paths = {source: os.path.join(
        prep_dir(prep), RAW_DIR, f"{source}.json") for source in WORK_LISTS}
    if not all(os.path.exists(path) for path in paths.values()):
        return None
    return {source: read_json(path) for source, path in paths.items()}


def work_items(source, raw):
    """{list: items}: the items of `raw`, the raw file of `source`, as
    data.json records them, without the fields kept only to check them, and
    of Notion's results only the pages of their own, each with its space, the
    first place of its path, or none at the top of the workspace."""
    if source == "jira":
        parents = {parent["key"]: parent for parent in raw["parents"]}
        return {name: [issue_item(raw["base_url"], issue, dated_by, raw["points_fields"], parents)
                       for issue in raw[name]]
                for name, dated_by in (("created", "created"), ("resolved", "resolutiondate"))}
    if source == "github":
        return {name: sorted((pr_item(pr, pr[stamp]) for pr in raw[name]), key=lambda item: (item["date"], item["url"]))
                for name, stamp in (("opened", "createdAt"), ("merged", "mergedAt"))}
    return {"created": sorted(({"title": result["title"], "url": result["url"], "path": result.get("path") or "",
                                "space": (result.get("path") or "").split(" / ")[0] or None,
                                "between": [search["start"], search["end"]]}
                               for search in raw["created"] for result in search["results"] if is_notion_page(result)),
                              key=lambda page: (page["between"][0], page["url"]))}


def issue_item(base_url, issue, dated_by, points_fields, parents):
    """A Jira issue as data.json records it, its link on the site at
    `base_url`, dated by the day of its field `dated_by`, its points the
    first of `points_fields` it has, or null when it isn't estimated, and its
    epic, {key, title, url}, or null, by epic_of() from `parents`. Jira's
    own sub-task flag says which issue is one, as type names differ from site
    to site."""
    fields = issue["fields"]
    epic = epic_of(fields, parents)
    return {"key": issue["key"], "title": fields.get("summary") or "", "type": fields["issuetype"]["name"],
            "epic": {"key": epic["key"], "title": epic["fields"].get("summary") or "",
                     "url": browse_url(base_url, epic["key"])} if epic else None,
            "status": fields["status"]["name"], "url": browse_url(base_url, issue["key"]),
            "date": (fields[dated_by] or "")[:10],
            "points": next((fields[field] for field in points_fields if fields.get(field) is not None), None)}


def epic_of(fields, parents):
    """The epic of the Jira issue whose fields are `fields`, as Jira gives
    it, or None: its parent, or for a sub-task, whose parent is a story, the
    story's parent, from `parents`, {key: story}."""
    parent = fields.get("parent")
    if is_sub_task(fields) and parent:
        return ((parents.get(parent["key"]) or {}).get("fields") or {}).get("parent")
    return parent


def pr_item(pr, stamp):
    """A pull request as data.json records it, dated by the day of `stamp`,
    when it was opened or merged, with its size: the lines it added and
    removed, and the files it changed."""
    return {"repo": pr["repository"]["nameWithOwner"], "number": pr["number"], "title": pr["title"],
            "url": pr["url"], "date": (stamp or "")[:10], "lines": pr["additions"] + pr["deletions"],
            "files": pr["changedFiles"]}


def items_problems(source, lists, days):
    """Why `lists`, {list: items} of `source`, don't follow their rules,
    empty when they do: each item an object with a title, a link and a date,
    one of `days`, but a Notion page its path and `between`, two of them, a
    Jira issue its points too, a number or null, and listed once."""
    problems = []
    for name, items in lists.items():
        problems += [f"the work's {source} {name}: {item!r:.80} needs a title, a link"
                     + (", its path and the range it was found in, within the period" if source == "notion"
                        else " and a day in the period")
                     + (", and points, a number or null" if source == "jira" else "")
                     for item in items if not _is_work_item(source, name, item, days)]
        urls = [item.get("url") for item in items if isinstance(item, dict)]
        problems += [f"the work's {source} {name} lists {url} more than once"
                     for url in sorted(set(urls), key=str) if urls.count(url) > 1]
    return problems


def _is_work_item(source, name, item, days):
    """Whether `item` of the list `name` of `source` follows its rules."""
    if source == "notion":
        return (_is_item(item, days, dated=False) and isinstance(item.get("path"), str)
                and isinstance(item.get("between"), list) and len(item["between"]) == 2
                and all(day in days for day in item["between"]))
    points = item.get("points") if isinstance(item, dict) else None
    return _is_item(item, days, dated=True) and (source != "jira" or points is None or is_number(points))


def _is_item(item, days, dated):
    """Whether `item` is an object with a title, a link and, when `dated`, a
    date, one of `days`. A link is a web address, http or https: a Jira
    item's is made from the site's base-url, which a self-hosted site may
    serve over http."""
    return (isinstance(item, dict) and _is_text(item.get("title"))
            and str(item.get("url", "")).startswith(("http://", "https://"))
            and (not dated or item.get("date") in days))


def person_problems(person, today):
    """Why `person` isn't a valid person.json on `today`, its sources aside,
    empty when it is: its fields are PERSON_FIELDS, NOTES_END too once set,
    the person is named by letters or digits, the period's days are dates as
    YYYY-MM-DD of a period that can be reported on, and NOTES_END a day after
    it, today at the latest. Its sources follow sources_problems()."""
    if not isinstance(person, dict):
        return ["the person must be a JSON object"]
    problems = []
    if sorted(set(person) - {NOTES_END}) != sorted(PERSON_FIELDS):
        problems.append(f"the person's fields must be {', '.join(PERSON_FIELDS)}, and {NOTES_END} once the notes "
                        f"were read to today, not {', '.join(person) or 'none'}")
    name = person.get("person")
    if not isinstance(name, str) or not as_name(name):
        problems.append(f"{name!r} must name the person, such as Jane Doe")
    days = {}
    for field in ("start", "end"):
        value = person.get(field)
        if isinstance(value, str) and is_day(value):
            days[field] = date.fromisoformat(value)
        else:
            problems.append(
                f"the period's {field}, {value!r}, must be a date as YYYY-MM-DD")
    if len(days) == 2 and (problem := period_problem(days["start"], days["end"], today)):
        problems.append(problem)
    if NOTES_END in person and "end" in days:
        value = person[NOTES_END]
        if not (isinstance(value, str) and is_day(value) and days["end"] < date.fromisoformat(value) <= today):
            problems.append(f"the notes' last day, {value!r}, must be a date as YYYY-MM-DD after the period's end "
                            "and not after today")
    return problems


def notes_days(person):
    """Every day the manager's notes are read on in `person`, a prep's
    person.json, as YYYY-MM-DD: the period's, or up to NOTES_END once set."""
    return days_between(person["start"], person.get(NOTES_END, person["end"]))


def period_days(person):
    """Every day of the review's period in `person`, a prep's person.json, as
    YYYY-MM-DD."""
    return days_between(person["start"], person["end"])


def sources_problems(sources, names):
    """Why `sources` doesn't say who the person is in each of the sources
    `names`, empty when it does: it has those sources, no others, and each
    holds its fields of SOURCES, each a text that isn't blank or, in
    LIST_FIELDS, a list of such texts, at least one, each once."""
    if not isinstance(sources, dict):
        return ["the sources must be a JSON object"]
    problems = []
    if sorted(sources) != sorted(names):
        problems.append(f"the sources must be {', '.join(names)}, "
                        f"not {', '.join(sources) or 'none'}")
    for source in names:
        if source not in sources:
            continue
        fields, found = SOURCES[source], sources[source]
        if not (isinstance(found, dict) and sorted(found) == sorted(fields)
                and all(_filled(found[field], field in LIST_FIELDS) for field in fields)):
            wanted = "{" + ", ".join(f'"{field}": ' + ('["...", ...]' if field in LIST_FIELDS else '"..."')
                                     for field in fields) + "}"
            problems.append(f"{source} must be {wanted}, not {found!r}")
    return problems


def _filled(value, is_list):
    """Whether `value` is a text that isn't blank or, `is_list`, a list of
    such texts, at least one, each once."""
    if not is_list:
        return _is_text(value)
    return (isinstance(value, list) and bool(value) and all(_is_text(item) for item in value)
            and len(set(value)) == len(value))


def _is_text(item):
    """Whether `item` is a text that isn't blank."""
    return isinstance(item, str) and bool(item.strip())


def name_words(text):
    """The words of a name, accents dropped and case folded, so José and jose
    are one word."""
    return [word for word in as_name(text).casefold().split("-") if word]


def company_names(key):
    """The names of the company setting `key`'s entries, such as each value
    of company.values, in the config's order."""
    return [next(iter(entry.values())) for entry in company_setting(key)]


def feedback_problems(feedback, kind, values):
    """Why `feedback`, the summary of what the manager gave in a step, `kind`
    a key of FEEDBACK_FILES, such as "other", doesn't have the parts of
    SUMMARY_PARTS, empty when it does, by summary_problems(): it may have no
    points, as a text may say nothing of the person."""
    return summary_problems(feedback, f"the {FEEDBACK_NAMES[kind]}", values)


def summary_problems(summary, what, values, days=None, undated_context=False):
    """Why `summary`, the summary of `what`, such as "the notes summary", doesn't
    have the parts of SUMMARY_PARTS, empty when it does: each a list of
    points, a point of VALUED_PARTS {"point", "values"}, its values up to
    MAX_VALUES of `values`, each once, any other a text; each point's text
    not blank, of at most MAX_POINT_WORDS words, and listed once. With `days`, the days the source was read on as
    YYYY-MM-DD, it is a reading's summary: every point, context too, has
    "evidence", what it rests on, each {date, link} with its link once, the
    date one of `days`, or null in a context point with `undated_context`,
    as one from an undated page. It may be empty, as a source may hold
    nothing to say."""
    if not (isinstance(summary, dict) and sorted(summary) == sorted(SUMMARY_PARTS)):
        found = ", ".join(summary) if isinstance(
            summary, dict) else repr(summary)
        return [f"{what} must have the parts {', '.join(SUMMARY_PARTS)}, not {found or 'none'}"]
    problems = []
    for part, points in summary.items():
        fields = point_fields(part, "evidence" if days is not None else None)
        if not (isinstance(points, list) and all(is_point(point, fields) for point in points)):
            problems.append(
                f"{what}'s {part} must be a list of points, each {point_shape(fields)}, or [] for none")
            continue
        texts = [point["point"] if fields else point for point in points]
        problems += [f"{what}'s {part} lists {text!r} more than once: list each once"
                     for text in sorted(set(texts)) if texts.count(text) > 1]
        problems += [f"{what}'s {part}: {text[:60]!r}... has {word_count(text)} words: keep a point to a "
                     f"sentence of up to {POINT_WORDS}, or split it"
                     for text in texts if word_count(text) > MAX_POINT_WORDS]
        if "values" in fields:
            problems += [f"{what}'s {part}: {point['point'][:60]!r}...'s values, {point['values']!r}, must each "
                         f"be one of the company's: {', '.join(values)}, listed once, at most {MAX_VALUES}, or [] "
                         "when none fits"
                         for point in points if len(point["values"]) > MAX_VALUES
                         or len(set(point["values"])) != len(point["values"]) or not set(point["values"]) <= set(values)]
        if "evidence" in fields:
            undated = part not in VALUED_PARTS and undated_context
            allowed = {*(days or []), *([None] if undated else [])}
            problems += [f"{what}'s {part}: {point['point'][:60]!r}...'s evidence must each be of a day the source "
                         f"was read on{', or null for an undated page' if undated else ''}, each link once"
                         f"{', and a page, which has no day, backs only a context point' if undated_context and part in VALUED_PARTS else ''}"
                         for point in points if not {item["date"] for item in point["evidence"]} <= allowed
                         or len({item["link"] for item in point["evidence"]}) != len(point["evidence"])]
    return problems


def summary_help(evidence, values):
    """Each part of a summary, for a help: what it holds and how its points
    are written, with `evidence`, the field naming what a point rests on, or
    None, and `values`, where the company values are listed."""
    return "\n".join(
        f"  {part:<11} {meaning}, each point {point_shape(point_fields(part, evidence))}"
        + (f", values every company value it clearly shows or calls for, as {values}, at most {MAX_VALUES}, or [] "
           "when none fits" if part in VALUED_PARTS else "")
        for part, meaning in SUMMARY_PARTS.items())


def point_fields(part, evidence=None):
    """The fields of a point of `part`: point, then values in VALUED_PARTS,
    and `evidence`, the field naming what it rests on in a reading's summary,
    cites in a reading's answer; none, a sentence alone, for a context point
    with no evidence."""
    valued = part in VALUED_PARTS
    if not (valued or evidence):
        return ()
    return ("point", *(("values",) if valued else ()), *((evidence,) if evidence else ()))


def point_shape(fields):
    """How a point with `fields` is written, for an error: a sentence when it
    has none."""
    shapes = {"point": '"..."', "values": '["...", ...] or []',
              "evidence": '[{"date": "YYYY-MM-DD", "link": "https://... or /path/to/note.md"}, ...]',
              "cites": '[1, 2, ...]'}
    return "{" + ", ".join(f'"{field}": {shapes[field]}' for field in fields) + "}" if fields else "a sentence"


def is_point(point, fields):
    """Whether `point` is a point with `fields`: an object of them, its point
    a text that isn't blank, its values a list of texts, its evidence a list
    of at least one {date, link}, the date a text or null, and its cites,
    a reading's, a list of at least one number, from 1, each once; with no
    fields, such a text alone."""
    if not fields:
        return _is_text(point)

    def listed(key, at_least_one, each):
        return isinstance(point[key], list) and (bool(point[key]) or not at_least_one) and all(map(each, point[key]))
    return (isinstance(point, dict) and sorted(point) == sorted(fields) and _is_text(point["point"])
            and ("values" not in point or listed("values", False, lambda value: isinstance(value, str)))
            and ("evidence" not in point or listed("evidence", True, _is_evidence))
            and ("cites" not in point or (listed("cites", True, _is_item_number) and len(set(point["cites"])) == len(point["cites"]))))


def _is_item_number(value):
    """Whether `value` is a whole number from 1, as an item's number."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _is_evidence(item):
    """Whether `item` is a piece of a point's evidence: {date, link}, the date
    a text or null, the link a web address or a file's absolute path."""
    return (isinstance(item, dict) and sorted(item) == ["date", "link"]
            and (item["date"] is None or isinstance(item["date"], str))
            and isinstance(item["link"], str) and (item["link"].startswith(WEB_LINK) or os.path.isabs(item["link"])))


def review_content_problems(review, data):
    """Why `review`, review_content.json's, isn't what a review found, empty
    when it is, as REVIEW_SHAPE: each finding the task of the section it is
    about, one an agent wrote for `data`, data.json, and what is wrong, of
    at most its MAX_WORDS words; none when nothing is."""
    what = REVIEW_CONTENT
    if not (isinstance(review, dict) and list(review) == ["findings"] and isinstance(review["findings"], list)
            and all(isinstance(finding, dict) and sorted(finding) == sorted(REVIEW_FIELDS)
                    and all(isinstance(finding[name], str) for name in REVIEW_FIELDS)
                    for finding in review["findings"])):
        return [f"{what} must be {REVIEW_SHAPE}"]
    sections = agent_tasks(data)
    problems = []
    for number, finding in enumerate(review["findings"], 1):
        field = f"{what}'s finding {number}"
        if finding["section"] not in sections:
            problems.append(
                f"{field}'s section must be one of {', '.join(sections)}")
        if not finding["finding"].strip():
            problems.append(
                f"{field} is empty: say what is wrong and what the evidence shows")
        elif problem := _length_problem(field, finding["finding"], "finding"):
            problems.append(problem)
    return problems


def agent_tasks(data):
    """The tasks of step 6's agents for `data`, data.json, in agent_files()'
    order: the step change's only with a previous feedback to compare with."""
    return [task for _, task, _ in agent_files() if task != STEP_CHANGE_TASK or data["previous"]]


def agent_files():
    """(file, task, check) of each file step 6's agents write, in the order
    the report shows them: the task that writes it and the function that
    says why its value breaks its rules against data.json, each called as
    check(value, data)."""
    return ((OBSERVATIONS_CONTENT, OBSERVATIONS_TASK, observations_content_problems),
            (STEP_CHANGE_CONTENT, STEP_CHANGE_TASK, step_change_content_problems),
            (VS_VALUES_CONTENT, VS_VALUES_TASK, vs_values_content_problems),
            (WORK_IMPACT_CONTENT, WORK_IMPACT_TASK, work_impact_content_problems))


def observations_content_problems(observations_content, data):
    """Why `observations_content` isn't the agent's recap of data.json's
    observations, in `data`, empty when it is, as OBSERVATIONS_SHAPE: for
    each part a recap of at most its MAX_WORDS words, naming no id, empty
    exactly when its table holds no point, and the self-reflection's points
    it cites, each once, none for an empty recap."""
    what = OBSERVATIONS_CONTENT
    if not (isinstance(observations_content, dict) and sorted(observations_content) == sorted(OBSERVATION_HEADINGS)
            and all(isinstance(content, dict) and sorted(content) == sorted(OBSERVATIONS_FIELDS)
                    and isinstance(content["recap"], str) and isinstance(content["self"], list)
                    and all(isinstance(cite, str) for cite in content["self"])
                    for content in observations_content.values())):
        return [f"{what} must be {OBSERVATIONS_SHAPE}"]
    selfs = feedback_points(data["self"])
    problems = []
    for part in OBSERVATION_HEADINGS:
        field, text, cites = f"{what}'s {part}", *(
            observations_content[part][key] for key in OBSERVATIONS_FIELDS)
        points = data["observations"][part]
        if unknown := [cite for cite in cites if cite not in selfs]:
            problems.append(f"{field} cites {', '.join(unknown)}, not a point of the self-reflection: cite its points "
                            "by their ids, such as S-G1")
        elif len(set(cites)) != len(cites):
            problems.append(
                f"{field} cites a point of the self-reflection more than once")
        elif cites and not text.strip():
            problems.append(f"{field} cites the self-reflection with no recap: the self-reflection only adds "
                            "detail to what the table's points show")
        if points and not text.strip():
            problems.append(f"{field} is empty: recap its table's points")
        elif not points and text.strip():
            problems.append(
                f"{field} must be empty, as its table holds no point")
        elif problem := _length_problem(field, text, "context" if part == "context" else "recap"):
            problems.append(problem)
        elif ids := POINT_ID_TEXT.findall(text):
            problems.append(
                f"{field} names {', '.join(ids)}: say what the points show in words, and cite the "
                "self-reflection's in self")
    return problems


def vs_values_content_problems(vs_values, data, ordered=True):
    """Why `vs_values`, vs_values_content.json's, isn't a line for each of
    data.json's company values, in `data`, empty when it is, as
    VS_VALUES_SHAPE: each value once, its dot one of DOTS, its line of at
    most its MAX_WORDS words, naming no id, and its evidence the period's
    points of going well and to improve and the self-reflection's, each
    once, a green or red line citing at least one of the period's, and the
    self-reflection only beside one; when `ordered`, the lines as
    vs_values_order() orders them."""
    what = VS_VALUES_CONTENT
    if not (isinstance(vs_values, dict) and list(vs_values) == ["values"] and isinstance(vs_values["values"], list)
            and all(isinstance(line, dict) and sorted(line) == sorted(VS_VALUE_FIELDS)
                    and all(isinstance(line[name], str) for name in ("value", "dot", "line"))
                    and isinstance(line["evidence"], list) and all(isinstance(item, str) for item in line["evidence"])
                    for line in vs_values["values"])):
        return [f"{what} must be {VS_VALUES_SHAPE}"]
    lines = vs_values["values"]
    named = [line["value"] for line in lines]
    names = [value["value"] for value in data["values"]]
    if sorted(named) != sorted(names):
        return [f"{what} must have a line for each company value, once: {', '.join(names)}"]
    period = {point["id"]
              for part in VALUED_PARTS for point in data["observations"][part]}
    selfs = set(feedback_points(data["self"]))
    problems = []
    for line in lines:
        field = f"{what}'s {line['value']}"
        if line["dot"] not in DOTS:
            problems.append(f"{field}'s dot must be one of {', '.join(DOTS)}")
        if not line["line"].strip():
            problems.append(
                f"{field}'s line is empty: say in a sentence how the person shows the value")
        elif problem := _length_problem(f"{field}'s line", line["line"], "vs_value"):
            problems.append(problem)
        elif ids := POINT_ID_TEXT.findall(line["line"]):
            problems.append(f"{field}'s line names {', '.join(ids)}: say what the points show in words, and cite "
                            "them in evidence")
        evidence = line["evidence"]
        if unknown := [item for item in evidence if item not in period | selfs]:
            problems.append(f"{field}'s evidence names {', '.join(unknown)}, not a point of going well or to "
                            "improve nor of the self-reflection: cite them by their ids, such as G1, I2 or S-G1")
        elif len(set(evidence)) != len(evidence):
            problems.append(
                f"{field}'s evidence names a point more than once: name each once")
        elif not period & set(evidence) and (evidence or line["dot"] in ("green", "red")):
            problems.append(f"{field} rests on no point of the period: cite what in going well or to improve shows "
                            "it" + (", as the self-reflection only adds detail" if evidence else ""))
    if ordered and not problems and lines != vs_values_order(lines):
        problems.append(f"{what} must list the green values first, then the red, then the black, each dot's by how "
                        "many points they cite, the most first: record them with set_vs_values.py, which orders them")
    return problems


def vs_values_order(lines):
    """`lines`, VS Values', the green first, then the red, then the black,
    each dot's by how many points it cites, the most first, those citing as
    many in the order given."""
    return sorted(lines, key=lambda line: (list(DOTS).index(line["dot"]), -len(line["evidence"])))


def step_change_content_problems(step_change, data):
    """Why `step_change`, step_change_content.json's, isn't the step change from the
    previous feedback to the period's points, those of data.json, `data`,
    empty when it is: null exactly when there is no
    previous feedback; else a summary, not empty, of at most its
    MAX_WORDS words, naming no id, and rows, each {previous_point,
    change, evidence}: the point one of the previous feedback's ids, a row for each aspect of it
    that went differently, or null; the change one of STEP_CHANGE_PARTS for
    the point's part, or for None when it has none; the evidence period
    point ids, each once, at least one but for an improved point, and for a
    row with no previous point a period context point among them; and every
    to-improve point of the previous feedback with at least one row."""
    what = STEP_CHANGE_CONTENT
    previous = data["previous"]
    if previous is None:
        return [] if step_change is None else [f"{what} must be null, as there is no previous feedback to compare with"]
    if not (isinstance(step_change, dict) and sorted(step_change) == ["rows", "summary"]
            and isinstance(step_change["summary"], str) and isinstance(step_change["rows"], list)):
        return [f"{what} must be {STEP_CHANGE_SHAPE}, as there is previous feedback"]
    baseline = feedback_points(previous)
    problems = []
    summary = step_change["summary"]
    if not summary.strip():
        problems.append(
            f"{what}'s summary is empty: summarise how the period compares with the previous feedback")
    elif problem := _length_problem(f"{what}'s summary", summary, "step_change"):
        problems.append(problem)
    elif ids := POINT_ID_TEXT.findall(summary):
        problems.append(f"{what}'s summary names {', '.join(ids)}: say what the points show in words, as ids "
                        "belong only in the rows' evidence")
    period = period_points(data["observations"])
    seen = []
    for number, row in enumerate(step_change["rows"], 1):
        field = f"{what}'s row {number}"
        if not (isinstance(row, dict) and sorted(row) == sorted(STEP_CHANGE_ROW)
                and (row["previous_point"] is None or isinstance(row["previous_point"], str))
                and isinstance(row["change"], str) and isinstance(row["evidence"], list)
                and all(isinstance(item, str) for item in row["evidence"])):
            problems.append(f'{field} must be {{"previous_point": "P-I1" or null, '
                            '"change": "...", "evidence": ["I2", ...]}}')
            continue
        point, change, evidence = row["previous_point"], row["change"], row["evidence"]
        if point is not None and point not in baseline:
            problems.append(f"{field}'s previous_point, {point!r}, must be one of the previous feedback's points: "
                            f"{', '.join(baseline) or 'it has none'}, or null for a period context point")
            continue
        seen.append(point)
        part = baseline[point][0] if point else None
        allowed = STEP_CHANGE_PARTS[part]
        if change not in allowed:
            problems.append(f"{field}'s change, {change!r}, must be {' or '.join(allowed)} for "
                            + (f"a {part} point of the previous feedback" if part
                               else "a row with no previous_point"))
        if unknown := [item for item in evidence if item not in period]:
            problems.append(f"{field}'s evidence names {', '.join(unknown)}, not points of the period: cite the "
                            "brief's ids, such as G1")
        elif len(set(evidence)) != len(evidence):
            problems.append(
                f"{field}'s evidence names a point more than once: name each once")
        elif not evidence and change != "improved":
            problems.append(
                f"{field}'s evidence is empty: cite the period points that show it, by their ids")
        elif point is None and not any(period[item][0] == "context" for item in evidence):
            problems.append(f"{field} has no previous_point, so its evidence must cite the period "
                            f"context point it stands for, such as {point_id('context', 1)}")
    if missing := [point for point, (part, _) in baseline.items() if part == "to_improve" and point not in seen]:
        problems.append(
            f"{what} has no row for {', '.join(missing)}: give every to-improve point of the previous feedback "
            "one, improved, still_to_improve or worsened")
    return problems


def work_impact_content_problems(work_impact, data, ordered=True):
    """Why `work_impact`, work_impact_content.json's, isn't the account of the
    work and its impact from `data`, data.json, empty when it is: at least one
    initiative, each {title, impact, paragraph, evidence}: its title a text,
    not blank, listed once; its impact, a line, and its paragraph not empty,
    each of at most its MAX_WORDS words, naming no id; its evidence at least one of work_evidence()'s
    references, each once, one of the period's among them; when `ordered`, the
    initiatives most recent first, by by_recency(); and its earlier work, by
    earlier_work_problems()."""
    what = WORK_IMPACT_CONTENT
    if not (isinstance(work_impact, dict) and sorted(work_impact) == ["earlier", "initiatives"]
            and isinstance(work_impact["initiatives"], list) and work_impact["initiatives"]):
        return [f"{what} must be {WORK_IMPACT_SHAPE}, with at least one initiative"]
    index = work_evidence(data)
    problems, titles = [], []
    for number, initiative in enumerate(work_impact["initiatives"], 1):
        field = f"{what}'s initiative {number}"
        if not (isinstance(initiative, dict) and sorted(initiative) == sorted(WORK_IMPACT_FIELDS)
                and all(isinstance(initiative[name], str) for name in ("title", "impact", "paragraph"))
                and isinstance(initiative["evidence"], list)
                and all(isinstance(item, str) for item in initiative["evidence"])):
            problems.append(
                f'{field} must be {{"title": "...", "impact": "...", "paragraph": "...", '
                '"evidence": ["G2", "PROJ-123", "acme/billing#12", "https://...", ...]}}')
            continue
        title, impact, paragraph, evidence = (initiative[name]
                                              for name in WORK_IMPACT_FIELDS)
        if not title.strip():
            problems.append(f"{field}'s title is empty: name the initiative")
        elif title in titles:
            problems.append(
                f"{field}'s title, {title!r}, names another initiative too: give each its own")
        titles.append(title)
        for name, text, part, empty in (("impact", impact, "work_impact_line", "say in a line the initiative's impact"),
                                        ("paragraph", paragraph, "work_impact", "say what the person did")):
            problems += _text_problems(f"{field}'s {name}", text, part, empty)
        problems += _evidence_problems(field, evidence, index, "the brief doesn't hold",
                                       "cite a point by its id, such as G1, an issue or epic by its key, such as "
                                       "PROJ-123, a pull request by its repository and number, such as acme/billing#12, "
                                       "or a page by its link")
        if evidence and all(index.get(item, {}).get("source") in CITED_FEEDBACKS for item in evidence):
            problems.append(f"{field} rests on no point or item of the period: cite what in the period shows it, or "
                            "leave it out, as the previous feedback only says where work started and the "
                            "self-reflection only adds detail")
    if ordered and not problems and work_impact["initiatives"] != by_recency(work_impact["initiatives"], index):
        problems.append(f"{what}'s initiatives must come most recent first, by their evidence's latest day: record "
                        "them with set_work_impact.py, which orders them")
    return problems + earlier_work_problems(work_impact["earlier"], data)


def earlier_work_problems(earlier, data):
    """Why `earlier`, work_impact_content.json's earlier work, isn't the list
    of it from `data`, data.json, empty when it is: empty exactly when there
    is no previous feedback; else up to MAX_EARLIER_BULLETS bullets, each
    {text, evidence}: its text not blank, of at most its MAX_WORDS words,
    naming no id; its evidence earlier_evidence()'s ids, each once, a
    previous feedback's among them."""
    what = f"{WORK_IMPACT_CONTENT}'s earlier"
    if not (isinstance(earlier, list) and all(
            isinstance(bullet, dict) and sorted(bullet) == [
                "evidence", "text"] and isinstance(bullet["text"], str)
            and isinstance(bullet["evidence"], list) and all(isinstance(item, str) for item in bullet["evidence"])
            for bullet in earlier)):
        return [f'{what} must be a list of {{"text": "...", "evidence": ["P-G1", ...]}}']
    if data["previous"] is None:
        return [] if not earlier else [f"{what} must be [], as there is no previous feedback"]
    index = earlier_evidence(data)
    problems = []
    if len(earlier) > MAX_EARLIER_BULLETS:
        problems.append(f"{what} has {len(earlier)} bullets: write up to {MAX_EARLIER_BULLETS}, the work that "
                        "mattered most")
    for number, bullet in enumerate(earlier, 1):
        field = f"{what}'s bullet {number}"
        problems += _text_problems(field, bullet["text"],
                                   "earlier_work", "say what the person worked on")
        problems += _evidence_problems(field, bullet["evidence"], index,
                                       "isn't a point of the previous feedback or the self-reflection",
                                       "cite the previous feedback's points and the self-reflection's by their ids, "
                                       "such as P-G1 and S-G2")
        if bullet["evidence"] and not any(index.get(item, {}).get("source") == "previous"
                                          for item in bullet["evidence"]):
            problems.append(f"{field} cites no point of the previous feedback: write only the earlier work it "
                            "names, the self-reflection adding detail")
    return problems


def _text_problems(field, text, part, empty):
    """Why `text`, the agent's `field` of `part`, a key of WORDS, breaks its
    rules, empty when it doesn't: not blank, `empty` saying what to write
    instead, of at most its MAX_WORDS words, naming no id."""
    if not text.strip():
        return [f"{field} is empty: {empty}"]
    if problem := _length_problem(field, text, part):
        return [problem]
    if ids := POINT_ID_TEXT.findall(text):
        return [f"{field} names {', '.join(ids)}: say what the points show in words, as ids belong only in its "
                "evidence"]
    return []


def _evidence_problems(field, evidence, index, outside, cite):
    """Why `evidence`, `field`'s, isn't at least one reference of `index`,
    each once, empty when it is, `outside` saying what a reference not in
    it is and `cite` how to cite."""
    if not evidence:
        return [f"{field}'s evidence is empty: cite the points and items it rests on"]
    if unknown := [item for item in evidence if item not in index]:
        return [f"{field}'s evidence names {', '.join(unknown)}, which {outside}: {cite}"]
    if len(set(evidence)) != len(evidence):
        return [f"{field}'s evidence names an item more than once: name each once"]
    return []


def by_recency(initiatives, index):
    """`initiatives` most recent first, by the latest day of their evidence in
    `index`, work_evidence()'s, those with none dated last, each kept in the
    order given among those of the same day."""
    def latest(initiative):
        days = [index[item]["date"]
                for item in initiative["evidence"] if index[item]["date"]]
        return (bool(days), max(days, default=""))
    return sorted(initiatives, key=latest, reverse=True)


def work_evidence(data):
    """{reference: {kind, title, key, link, date, source}}: everything an
    initiative of the work may cite in `data`, data.json: each period point by
    its id, its kind "point", its text as title, no key nor link, its latest
    evidence's day and its source; each Jira issue, its epic and pull request
    by its key, the issue's or epic's, or the pull request's repository and
    number, and each Notion page, which has none, by its link, its kind one of
    WORK_KINDS, its title, its key, NOTION_KEY for a page, its link, its day
    its latest in data.json, an epic's its issues' latest and a page's the
    last of the range it was found in, and no source; and each point of the
    previous feedback and of the self-reflection by its id, by
    earlier_evidence(). A key that is some issue's epic is an epic, even when
    the person reported it too."""
    index = {point["id"]: {"kind": "point", "title": point["point"], "key": None, "link": None,
                           "date": point["date"], "source": point["source"]}
             for _, point in period_points(data["observations"]).values()}
    index.update(earlier_evidence(data))

    def add(kind, title, key, link, day):
        found = index.setdefault(link if kind == "page" else key, {"kind": kind, "title": title, "key": key,
                                                                   "link": link, "date": day, "source": None})
        found["date"] = max(found["date"] or "", day or "") or None
        if kind == "epic":
            found["kind"] = kind
    for issue in (*data["jira"]["created"], *data["jira"]["resolved"]):
        add("issue", issue["title"], issue["key"], issue["url"], issue["date"])
        if epic := issue["epic"]:
            add("epic", epic["title"], epic["key"], epic["url"], issue["date"])
    for pr in (*data["github"]["opened"], *data["github"]["merged"]):
        add("pr", pr["title"],
            f'{pr["repo"]}#{pr["number"]}', pr["url"], pr["date"])
    for page in data["notion"]["created"]:
        add("page", page["title"], NOTION_KEY, page["url"], page["between"][1])
    return index


def earlier_evidence(data):
    """{id: {kind, title, key, link, date, source}}: everything the earlier
    work may cite in `data`, data.json: each point of the previous feedback
    and of the self-reflection, as work_evidence() gives a period point, with
    no day."""
    return {**_feedback_evidence(data, "previous"), **_feedback_evidence(data, "self")}


def _feedback_evidence(data, name):
    """The points of `data`'s feedback `name`, "previous" or "self", by their
    ids, as work_evidence() gives a point, with no day; none when it has no
    points."""
    return {point["id"]: {"kind": "point", "title": point["point"], "key": None, "link": None, "date": None,
                          "source": name}
            for _, point in feedback_points(data[name]).values()}


def _length_problem(what, text, part):
    """Why `text`, `what`, an agent's text of `part`, a key of WORDS, is too
    long, or None: more than its MAX_WORDS words, the error giving the target
    alone."""
    if word_count(text) <= MAX_WORDS[part]:
        return None
    return (f"{what} has {word_count(text)} words, more than {WORDS[part]}: cut it to about "
            f"{WORDS[part]}, keeping what matters most")


def period_points(observations):
    """{id: (part, point)}: every point of the period in `observations`,
    data.json's, by its id, in the tables' order."""
    return {point["id"]: (part, point) for part in OBSERVATION_HEADINGS for point in observations[part]}


def feedback_points(feedback):
    """{id: (part, point)}: every point of `feedback`, the previous feedback
    or the self-reflection as data.json holds it, by its id, part by part;
    none when it is null, as data.json holds one with no points."""
    return {point["id"]: (part, point) for part in SUMMARY_PARTS for point in (feedback[part] if feedback else [])}


def summary_text(point):
    """The text of `point`, a summary's: a context point is a sentence
    alone."""
    return point if isinstance(point, str) else point["point"]


def point_id(part, number, prefix=""):
    """The id of the `number`th point of `part`, from 1, in its table, after
    `prefix`, PREVIOUS_ID or SELF_ID in the two feedbacks: G1, I2, C3, P-G1
    or S-G1."""
    return f"{prefix}{POINT_IDS[part]}{number}"


def types_text(by_type):
    """A breakdown by type, [{type, issues}], as the report writes it, such
    as "2 Task, 1 Bug": how the report and its check write it, so they
    agree."""
    return ", ".join(f"{entry['issues']} {entry['type']}" for entry in by_type)


def average_text(average):
    """The story points' `average` as the report writes it, such as
    "avg=3.3", or "none estimated" when it is null."""
    return "none estimated" if average is None else f"avg={number(average)}"


def repos_text(count):
    """How many repositories pull requests are in, as the report writes it,
    such as "in 3 repositories"."""
    return f"in {count} {plural(count, 'repository', 'repositories')}"


def repo_code(repo, order):
    """The repository `repo`'s code in the report, a letter by its place in
    `order`, data.json's repo_order, A for the first, as an epic's key names
    it in the charts; None for one beyond it."""
    return chr(ord("A") + order.index(repo)) if repo in order else None


def size_text(median, merged):
    """What the PRs size's figure, the `median` lines changed of the `merged`
    pull requests, how many they are, is, as the report writes it, such as
    "median, in 696 merged PRs", or "none merged" when there is none, the
    figure then 0."""
    if median is None:
        return "none merged"
    return f"median, in {merged} merged {plural(merged, 'PR', 'PRs')}"


def details_text(count, names=("point", "points")):
    """What a table's fold says, its `count` items among it, by `names`, the
    one and the many: "Details (29 points)"."""
    return f"Details ({count} {plural(count, *names)})"


def week_text(week):
    """A Notion page's `week`, its first and last day, as the report writes
    it, the month as the charts' axes name it: "13–19 Jul", "28 Jul–3 Aug"
    across two months, or "13 Jul" for a single day."""
    first, last = (date.fromisoformat(day) for day in week)
    if first == last:
        return day_text(week[0])
    start = f"{first.day}" if first.month == last.month else f"{first.day} {first:%b}"
    return f"{start}–{last.day} {last:%b}"


def newest(dated):
    """`dated`, each with a date, the most recent first, those with none
    first, as the most recent of all, those of a day in the order given."""
    return sorted(dated, key=lambda item: newest_key(item["date"]), reverse=True)


def newest_key(day):
    """The key that sorts, with reverse=True, items by `day`, YYYY-MM-DD or
    None, from the latest, those with none first, as the most recent of all,
    each kept in the order given."""
    return (day is None, day or "")


def latest_day(evidence):
    """The latest day of `evidence`, each {date, link}, the date YYYY-MM-DD or
    None, or None when none is dated, which newest_key() ranks first: the
    day a point of a reading ranks by, so a page beside dated evidence
    doesn't make the point the most recent."""
    return max((item["date"] for item in evidence if item["date"]), default=None)


def day_text(day):
    """A day, as YYYY-MM-DD, as the report writes it, the month as the charts'
    axes name it: "13 Jul"."""
    value = date.fromisoformat(day)
    return f"{value.day} {value:%b}"


def reference_text(source, item):
    """What a reading's reference to `item`, an evidence of `source`, says: its
    source and day, such as "Slack 14 Oct", or, undated, as a page has no day,
    the page's title, its file's name without .md, such as "Page Jane"."""
    if item["date"] is None:
        return f"{PAGE_REFERENCE} {page_title(os.path.basename(item['link']).removesuffix('.md'))}"
    return f"{REFERENCE_NAMES[source]} {day_text(item['date'])}"


def link_href(link, folder):
    """An evidence's `link` as a link in a report in the folder `folder`
    reaches it: a web address as it is, a file by its path relative to the
    folder, as a Markdown preview opens a relative path, but reads an
    absolute one from its workspace and opens no file:// address, with its
    spaces and other such characters escaped, so the link doesn't break."""
    return link if link.startswith(WEB_LINK) else quote(os.path.relpath(link, folder))
