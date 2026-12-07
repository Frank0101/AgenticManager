"""End-to-end tests for skills/agentic-manager-perf-review-prep/scripts/find_jira_account.py,
init_prep.py, find_person.py, set_identities.py, rules.py, set_summary.py,
read_notes.py, fetch_work.py, read_notion.py, set_notion.py, read_slack.py, prepare_report.py,
set_observations.py, set_step_change.py and finish_report.py: they run each as a script, as the agent does, from looking the person up in Jira and
starting the prep on the account found, through who the
person is in each other source, the current manager feedback, the other feedback
and the previous feedback, the manager's notes, the person's work and their Slack
messages, to the report and the final check. Each script's functions have unit tests of
their own, in test_<script>.py.
Run with: python3 tests/run.py agentic-manager-perf-review-prep

The scripts run against the library's tests' fake Jira, served on a local
port and set as the config's base-url, and its fake gh, put first on PATH,
so nothing reaches a service. The fake Jira holds the person's account and
two of their issues, one they resolved in the period, under an epic, and one
they created in it; the fake gh is in one organisation, where the person
opened and merged one pull request in the period, so the work flows through to the final check with an
item in every list. The period is a single day, which fetch_work.py
searches whole. Notion and Slack are the agent's, through their MCPs, so the
test gives their scripts what a search and a subagent would. HOME points at a temporary folder holding the test's own config, and
TMPDIR at the same folder, so nothing falls back to the system temp folder.
"""

import html
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date

TEST_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(TEST_DIR))
SCRIPTS = os.path.join(REPO_ROOT, "skills",
                       os.path.basename(TEST_DIR), "scripts")
FAKES = os.path.join(os.path.dirname(TEST_DIR), "agentic-manager-utils-lib")
sys.path.insert(0, FAKES)
sys.path.insert(0, SCRIPTS)
import common  # noqa: E402
import jira_fake  # noqa: E402
from gh_fake import FAKE_GH  # noqa: E402
from jira_fake import FakeJira  # noqa: E402

ACCOUNT_SCRIPT = os.path.join(SCRIPTS, "find_jira_account.py")
INIT_SCRIPT = os.path.join(SCRIPTS, "init_prep.py")
FIND_SCRIPT = os.path.join(SCRIPTS, "find_person.py")
IDENTITIES_SCRIPT = os.path.join(SCRIPTS, "set_identities.py")
SUMMARY_SCRIPT = os.path.join(SCRIPTS, "set_summary.py")
RULES_SCRIPT = os.path.join(SCRIPTS, "rules.py")
NOTES_SCRIPT = os.path.join(SCRIPTS, "read_notes.py")
WORK_SCRIPT = os.path.join(SCRIPTS, "fetch_work.py")
NOTION_SCRIPT = os.path.join(SCRIPTS, "set_notion.py")
NOTION_TASK_SCRIPT = os.path.join(SCRIPTS, "read_notion.py")
REPORT_SCRIPT = os.path.join(SCRIPTS, "finish_report.py")
PREPARE_SCRIPT = os.path.join(SCRIPTS, "prepare_report.py")
OBSERVATIONS_SCRIPT = os.path.join(SCRIPTS, "set_observations.py")
STEP_CHANGE_SCRIPT = os.path.join(SCRIPTS, "set_step_change.py")
WORK_IMPACT_SCRIPT = os.path.join(SCRIPTS, "set_work_impact.py")
VALUES_SCRIPT = os.path.join(SCRIPTS, "set_vs_values.py")
SLACK_SCRIPT = os.path.join(SCRIPTS, "read_slack.py")
TOKEN = "s3cret-token"
JANE = {"accountId": "5b10ac8d82e05b22cc7d4ef5", "accountType": "atlassian", "displayName": "Jane Doe",
        "emailAddress": "jane@acme.test", "active": True}
# The period is today alone, so each reading has one month to read.
TODAY = date.today()
STAMP = f"{TODAY.isoformat()}T10:00:00Z"
# The person's pull request, opened and merged in the period.
PR = {"number": 7, "title": "Move invoices to the new billing service", "repository": {"nameWithOwner": "acme/billing"},
      "url": "https://github.com/acme/billing/pull/7", "createdAt": STAMP, "mergedAt": STAMP,
      "additions": 40, "deletions": 8, "changedFiles": 3, "author": {"login": "janedoe"}, "updatedAt": STAMP}
# What the fake gh answers, by the words of each command: signed in, the
# commit search by the Jira email, the login's profile, one organisation,
# and the pull request to both of fetch_work.py's searches, those opened and
# those merged in the period.
GH_ANSWERS = {"auth status": {}, "api": {"items": [{"author": {"login": "janedoe"}}]},
              "api users/janedoe": {"name": "Jane Doe"}, "api user/orgs?per_page=100": [{"login": "acme"}],
              "search pulls": [PR]}
EPIC = {"key": "PROJ-1", "fields": {"summary": "Billing migration",
                                    "issuetype": {"name": "Epic", "subtask": False}}}
# The person's issues: one they resolved in the period, under the epic, and
# one they created in it.
RESOLVED = {"key": "PROJ-12", "id": "10012", "fields": {
    "summary": "Migrate invoices", "issuetype": {"name": "Story", "subtask": False}, "status": {"name": "Done"},
    "created": "2026-01-05T10:00:00.000+0000", "resolutiondate": f"{TODAY.isoformat()}T10:00:00.000+0000",
    "parent": EPIC, "assignee": {"accountId": JANE["accountId"]}, "reporter": None, "customfield_10016": 5,
    "updated": f"{TODAY.isoformat()}T10:00:00.000+0000"}}
CREATED = {"key": "PROJ-13", "id": "10013", "fields": {
    "summary": "Retire the old billing service", "issuetype": {"name": "Story", "subtask": False}, "status": {"name": "To Do"},
    "created": f"{TODAY.isoformat()}T09:00:00.000+0000", "resolutiondate": None, "parent": None,
    "assignee": None, "reporter": {"accountId": JANE["accountId"]}, "updated": f"{TODAY.isoformat()}T09:00:00.000+0000"}}
# Who the person is in each source but Jira, as the manager confirmed.
CONFIRMED = {"github-cli": {"id": "janedoe", "name": "Jane Doe"},
             "notion-mcp": {"id": "2a4c1e8f-1234-4abc-9def-0123456789ab", "name": "Jane Doe"},
             "slack-mcp": {"id": "U012AB3CD", "name": "Jane Doe"},
             "logseq-fs": {"links": ["Jane"]}}
MANAGER_FEEDBACK = {"going_well": [{"point": "Has \"led\" the billing migration well since May, $quoted",
                                    "values": ["Ownership"]}],
                    "to_improve": [], "context": ["Came back from a long leave in May"]}
VALUES = [{"value": "Ownership", "meaning": "Sees work through to its end"}]
FEEDBACK = {"going_well": [{"point": "Delivered the billing migration on time", "values": []}],
            "to_improve": [], "context": []}
PAGE = {"title": "Billing plan",
        "url": "https://www.notion.so/billing-plan", "path": "Engineering"}
LINK = "https://acme.slack.com/archives/C1/p1"


def jira_routes():
    """The fake Jira's answers: the person's account, found by their name
    and read by its id; the site's fields, one of story points; and their
    issues, resolved or created as the JQL asks."""
    return {"/rest/api/3/user/search": [JANE],
            "/rest/api/3/field": [{"id": "customfield_10016", "name": "Story point estimate"},
                                  {"id": "summary", "name": "Summary"}],
            "/rest/api/3/user": lambda query: JANE if query["accountId"] == JANE["accountId"]
            else (404, {"errorMessages": ["not found"]}),
            "/rest/api/3/search/jql": lambda query: {
                "issues": [RESOLVED if "statusCategory = Done" in query["jql"] else CREATED]}}


class ScriptsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, cls.base_url = jira_fake.serve()

    @classmethod
    def tearDownClass(cls):
        jira_fake.stop(cls.server)

    def setUp(self):
        jira_fake.reset()
        FakeJira.routes = jira_routes()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.realpath(tmp.name)
        path = os.path.join(self.root, ".config",
                            "agentic-manager", "config.json")
        os.makedirs(os.path.dirname(path))
        graph = os.path.join(self.root, "graph", "journals")
        os.makedirs(graph)
        with open(os.path.join(graph, f"{TODAY:%Y_%m_%d}.md"), "w", encoding="utf-8") as f:
            f.write("- [[Jane]] presented the migration to the team\n")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"sources": {"workflow": {"jira-api": {"enabled": True, "base-url": self.base_url,
                                                             "email": "me@acme.test", "api-token": TOKEN}},
                                   "source_control": {"github-cli": {"enabled": True}},
                                   "local_vault": {"logseq-fs": {"enabled": True, "path": os.path.dirname(graph)}}},
                       "output": {"root": os.path.join(self.root, "out")},
                       "company": {"values": VALUES}}, f)
        self.bin_dir = os.path.join(self.root, "bin")
        os.makedirs(self.bin_dir)
        with open(os.path.join(self.bin_dir, "gh"), "w", encoding="utf-8") as f:
            f.write(FAKE_GH)
        os.chmod(os.path.join(self.bin_dir, "gh"), 0o755)
        self.gh_answers = os.path.join(self.root, "gh.json")
        with open(self.gh_answers, "w", encoding="utf-8") as f:
            json.dump(GH_ANSWERS, f)

    def run_script(self, script, *args, stdin=""):
        """(exit code, stdout, stderr) of the script, given `stdin`."""
        env = dict(os.environ, HOME=self.root, TMPDIR=self.root, FAKE_GH_ANSWERS=self.gh_answers,
                   FAKE_GH_LIB=FAKES, FAKE_GH_LOG=os.path.join(
                       self.root, "gh.log"),
                   PATH=self.bin_dir + os.pathsep + os.environ["PATH"])
        proc = subprocess.run([sys.executable, script, *args], env=env, input=stdin,
                              capture_output=True, text=True)
        return proc.returncode, proc.stdout, proc.stderr

    def run_ok(self, script, *args, stdin=""):
        """The JSON the script printed, once it ran well."""
        code, out, err = self.run_script(script, *args, stdin=stdin)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def read_slack(self, prep):
        """Runs the Slack reading as the agent does, its subagents
        answering: a task for the month, then the judge's, which cites the
        items the month listed."""
        started = self.run_ok(SLACK_SCRIPT, "start", "--prep", prep)
        month = f"month:{TODAY:%Y-%m}"
        self.assertEqual(([line.split(": ")[0] for line in started["tasks"]], started["judge"].split(": ")[0]),
                         ([f"Task {month}"], "Task slack"))
        listed = {"searched": [{"search": search, "from": TODAY.isoformat(), "to": TODAY.isoformat(), "pages": 1}
                               for search in ("sent", "mentioned")],
                  "items": [{"date": TODAY.isoformat(), "link": LINK, "description": "Posted the billing rollout plan"}]}
        read = self.run_ok(SLACK_SCRIPT, "submit", "--prep",
                           prep, "--task", month, stdin=json.dumps(listed))
        self.assertEqual(read["judge"], started["judge"])
        self.assertTrue(os.path.exists(read["judge"].split(": ", 1)[1]))
        summary = {"going_well": [], "to_improve": [],
                   "context": [{"point": "Posted the billing rollout plan", "cites": [1]}]}
        self.assertTrue(os.path.exists(self.run_ok(SLACK_SCRIPT, "submit", "--prep",
                        prep, stdin=json.dumps(summary))["path"]))

    def test_starts_the_prep_and_checks_it(self):
        # As the skill runs them: find_jira_account.py looks the person up,
        # init_prep.py starts the prep on the account
        # found, find_person.py looks them up in GitHub and the vault,
        # set_identities.py records who they are, rules.py prints what the
        # summaries follow, set_summary.py records the summaries of the
        # current manager feedback, the other feedback and the previous feedback, read_notes.py hands out the notes'
        # task and takes its summary, fetch_work.py and set_notion.py
        # record the work, read_slack.py the Slack messages, prepare_report.py
        # builds data.json from the raw files and the briefs, set_observations.py
        # and set_step_change.py record the agent's text and finish_report.py
        # the report from them, checking the whole prep, which fails once the folder holds
        # a file of the agent's.
        found = self.run_ok(ACCOUNT_SCRIPT, "--person", "Jane Doe")
        self.assertEqual([account["accountId"] for account in found["accounts"]], [
                         JANE["accountId"]])
        # The prep is named after the account, whatever the manager calls
        # the person, and person.json keeps the manager's name and, until
        # step 2, only the Jira account.
        result = self.run_ok(INIT_SCRIPT, "--person", "Jane", "--account", JANE["accountId"],
                             "--start", TODAY.isoformat(), "--end", TODAY.isoformat())
        prep = result["prep"]
        self.assertEqual(prep, f"Jane-Doe_{TODAY:%y-%m-%d}")
        jira = {"jira-api": {"id": JANE["accountId"],
                             "name": "Jane Doe", "email": "jane@acme.test"}}
        self.assertEqual(result["person"], {"person": "Jane", "start": TODAY.isoformat(), "end": TODAY.isoformat(),
                                            "sources": jira})
        self.assertEqual(self.run_ok(FIND_SCRIPT, "--prep", prep), {
            "person": "Jane", "email": "jane@acme.test", "github": [{"login": "janedoe", "name": "Jane Doe"}],
            "vault": [{"link": "Jane", "mentions": 1, "page": False, "alias_of": None}]})
        self.assertEqual(self.run_ok(IDENTITIES_SCRIPT, "--prep", prep, stdin=json.dumps(CONFIRMED))["sources"],
                         {**jira, **CONFIRMED})
        self.assertEqual({key: value for key, value in self.run_ok(RULES_SCRIPT).items()
                          if key == "values"}, {"values": VALUES})
        for kind, recorded in [("manager", MANAGER_FEEDBACK), ("other", FEEDBACK), ("previous", FEEDBACK),
                               ("self", FEEDBACK)]:
            with open(self.run_ok(SUMMARY_SCRIPT, "--prep", prep, "--of", kind, stdin=json.dumps(recorded))["path"],
                      encoding="utf-8") as f:
                self.assertEqual(json.load(f), recorded)
        started = self.run_ok(NOTES_SCRIPT, "start", "--prep", prep)
        self.assertTrue(started["task"].startswith("Task notes: "))
        summary = {"going_well": [{"point": "Presented the migration to the team", "values": ["Ownership"],
                                   "cites": [1]}], "to_improve": [], "context": []}
        self.assertTrue(os.path.exists(self.run_ok(NOTES_SCRIPT, "submit", "--prep",
                        prep, stdin=json.dumps(summary))["path"]))
        # The work: Jira searched by the person's account there, both lists, the
        # pull request, opened and merged, and the Notion pages a search
        # found.
        fetched = self.run_ok(WORK_SCRIPT, "--prep", prep)
        self.assertEqual(fetched["counts"],
                         {"jira.resolved": 1, "jira.created": 1, "github.opened": 1, "github.merged": 1})
        searches = [query["jql"] for path,
                    query in FakeJira.requests if path == "/rest/api/3/search/jql"]
        self.assertEqual((len(searches), all(f'= "{JANE["accountId"]}"' in jql for jql in searches)),
                         (2, True))
        with open(fetched["raw"][0], encoding="utf-8") as f:
            jira = json.load(f)
        self.assertEqual(([issue["key"] for issue in jira["resolved"]], [issue["key"] for issue in jira["created"]],
                          jira["resolved_jql"], jira["base_url"]),
                         (["PROJ-12"], ["PROJ-13"], searches[1], self.base_url))
        with open(fetched["raw"][1], encoding="utf-8") as f:
            github = json.load(f)
        self.assertEqual(
            (github["opened"], github["merged"], github["orgs"]), ([PR], [PR], ["acme"]))
        # The task for the subagent that searches Notion lists the week's
        # arguments, with the person's Notion id; it records what it found.
        notion_task = self.run_ok(NOTION_TASK_SCRIPT, "start", "--prep", prep)
        self.assertEqual(notion_task["searches"], 1)
        with open(notion_task["task"].split(": ", 1)[1], encoding="utf-8") as f:
            task_text = f.read()
        self.assertIn(
            f'"created_by_user_ids": ["{CONFIRMED["notion-mcp"]["id"]}"]', task_text)
        self.assertIn(
            f"- {TODAY.isoformat()} to {TODAY.isoformat()}: `", task_text)
        day = {"start": TODAY.isoformat(), "end": TODAY.isoformat()}
        recorded = self.run_ok(NOTION_SCRIPT, "--prep", prep, stdin=json.dumps(
            {"created": [{**day, "results": [{**PAGE, "type": "page"}, {**PAGE, "type": "page", "url": PAGE["url"] + "-2"},
                                             {**PAGE, "type": "database", "url": PAGE["url"] + "-db"}]}]}))
        self.assertEqual(recorded["pages"], 2)
        self.read_slack(prep)
        # The listed conversations are kept in _raw, and every file the prep
        # holds so far is one it may hold.
        self.assertTrue(os.path.exists(os.path.join(
            result["prep_dir"], "_raw", "slack_items.json")))
        self.assertLessEqual({name for name in os.listdir(result["prep_dir"]) if not name.startswith(".")},
                             common.expected_files(prep))
        # The data, built from the raw files with no network, then the
        # briefs and a task for each.
        prepared = self.run_ok(PREPARE_SCRIPT, "--prep", prep)
        with open(os.path.join(result["prep_dir"], "data.json"), encoding="utf-8") as f:
            work = json.load(f)
        briefs = []
        for path in prepared["briefs"]:
            with open(path, encoding="utf-8") as f:
                briefs.append(json.load(f))
        brief, values_brief, step_change_brief, work_brief = briefs
        self.assertEqual([line.split(":", 1)[0] for line in prepared["tasks"]],
                         ["Task work-impact", "Task observations", "Task vs-values", "Task step-change"])
        self.assertEqual(work["jira"]["resolved"], [
            {"key": "PROJ-12", "title": "Migrate invoices", "type": "Story",
             "epic": {"key": "PROJ-1", "title": "Billing migration", "url": f"{self.base_url}/browse/PROJ-1"},
             "status": "Done",
             "url": f"{self.base_url}/browse/PROJ-12", "date": TODAY.isoformat(), "points": 5}])
        self.assertEqual((work["jira"]["focus"], work["github"]["opened"]), (
            [{"key": "PROJ-1", "title": "Billing migration",
                "url": f"{self.base_url}/browse/PROJ-1", "issues": 1, "share": 100}],
            [{"repo": "acme/billing", "number": 7, "title": PR["title"], "url": PR["url"], "date": TODAY.isoformat(),
              "lines": 48, "files": 3}]))
        # No report until observations_content.json and step_change_content.json are written,
        # then the report, from data.json: one resolved issue of 5 points,
        # one created, each linked to its search.
        code, out, _ = self.run_script(REPORT_SCRIPT, "--prep", prep)
        self.assertEqual((code, json.loads(out)["report"]), (1, None))
        self.assertIn("observations_content.json is missing", out)
        self.assertIn("step_change_content.json is missing", out)
        self.assertIn("work_impact_content.json is missing", out)
        self.assertIn("vs_values_content.json is missing", out)
        # The work and its impact cites what the brief holds, by its key or
        # id, the previous feedback's and the self-reflection's only beside the
        # period's, and its earlier work the previous feedback's points.
        self.assertEqual((work_brief["previous"]["going_well"][0]["id"], work_brief["self"]["going_well"][0]["id"]),
                         ("P-G1", "S-G1"))
        epic = next(group["key"]
                    for group in work_brief["epics"] if group["key"])
        pr = f'{work_brief["pull_requests"][0]["repo"]}{work_brief["pull_requests"][0]["prs"][0].split(" · ")[0]}'
        initiative = {"title": "Billing", "impact": "Invoices moved to the new system.",
                      "paragraph": "Jane migrated the invoices."}
        earlier = {"text": "Delivered the earlier billing work on time.",
                   "evidence": ["P-G1", "S-G1"]}
        for evidence, bullet, expected in ((["https://example.test/elsewhere"], earlier, "which the brief doesn't hold"),
                                           ([PR["url"]], earlier,
                                            "a pull request by its repository and number"),
                                           (["P-G1", "S-G1"], earlier,
                                            "rests on no point or item of the period"),
                                           ([epic], {**earlier, "evidence": ["S-G1"]},
                                            "cites no point of the previous feedback")):
            code, _, err = self.run_script(WORK_IMPACT_SCRIPT, "--prep", prep, stdin=json.dumps(
                {"initiatives": [{**initiative, "evidence": evidence}], "earlier": [bullet]}))
            self.assertEqual(code, 1)
            self.assertIn(expected, err)
        self.run_ok(WORK_IMPACT_SCRIPT, "--prep", prep, stdin=json.dumps(
            {"initiatives": [{**initiative, "evidence": [epic, pr, "P-G1", "S-G1"]}], "earlier": [earlier]}))
        # Each part is recapped exactly when its table holds points.
        content = {part: {"recap": "Jane did well." if brief[part] else "", "self": []} for part in (
            "going_well", "to_improve", "context")}
        code, _, err = self.run_script(OBSERVATIONS_SCRIPT, "--prep", prep, stdin=json.dumps(
            {**content, "going_well": {"recap": "", "self": []}}))
        self.assertEqual(code, 1)
        self.assertIn("going_well is empty", err)
        self.run_ok(OBSERVATIONS_SCRIPT, "--prep",
                    prep, stdin=json.dumps(content))
        # A line for each company value: a green one rests on a point of the
        # period, a black one may rest on none.
        lines = [{"value": value["value"], "dot": "black", "line": "Too little yet to judge.",
                  "evidence": []} for value in values_brief["values"]]
        code, _, err = self.run_script(VALUES_SCRIPT, "--prep", prep, stdin=json.dumps(
            {"values": [{**lines[0], "dot": "green"}, *lines[1:]]}))
        self.assertEqual(code, 1)
        self.assertIn("rests on no point of the period", err)
        self.run_ok(VALUES_SCRIPT, "--prep", prep,
                    stdin=json.dumps({"values": lines}))
        # The step change compares with the previous feedback: it raised
        # nothing to improve, so it needs no row.
        self.assertEqual(
            step_change_brief["previous"]["going_well"][0]["point"], FEEDBACK["going_well"][0]["point"])
        code, _, err = self.run_script(
            STEP_CHANGE_SCRIPT, "--prep", prep, stdin="null")
        self.assertEqual(code, 1)
        self.assertIn("step_change_content.json must be {", err)
        self.run_ok(STEP_CHANGE_SCRIPT, "--prep", prep, stdin=json.dumps(
            {"summary": "Jane kept delivering on time.", "rows": []}))
        made = self.run_ok(REPORT_SCRIPT, "--prep", prep)
        with open(made["report"], encoding="utf-8") as f:
            report = f.read()
        self.assertEqual((made["problems"], [f"<a href=\"{html.escape(work['jira'][f'{name}_search_url'])}\">{n}</a> ({made_of})" in report
                                             for n, name, made_of in ((1, "resolved", "1 Story"),
                                                                      (5, "resolved_points",
                                                                       "avg=5"),
                                                                      (1, "created", "1 Story"))]),
                         ([], [True, True, True]))
        open(os.path.join(result["prep_dir"], "draft.md"), "w").close()
        code, out, err = self.run_script(REPORT_SCRIPT, "--prep", prep)
        self.assertEqual(code, 1)
        self.assertIn("draft.md", out)

    def test_failures(self):
        # name: (script, arguments, exit code, expected on stderr)
        period = ["--start", "2026-01-01", "--end", "2026-06-30"]
        cases = [("no person", INIT_SCRIPT, ["--account", JANE["accountId"], *period], 2, "--person"),
                 ("no account", INIT_SCRIPT, [
                  "--person", "Jane Doe", *period], 2, "--account"),
                 ("not a date", INIT_SCRIPT, ["--person", "Jane Doe", "--account", JANE["accountId"],
                                              "--start", "01/01/2026", "--end", "2026-06-30"], 2, "YYYY-MM-DD"),
                 ("ends after today", INIT_SCRIPT, ["--person", "Jane Doe", "--account", JANE["accountId"],
                                                    "--start", "2026-01-01", "--end", "2999-01-01"], 1, "after today"),
                 ("an account Jira doesn't have", INIT_SCRIPT, ["--person", "Jane Doe", "--account", "a9", *period],
                  1, "Jira has no person's account a9"),
                 ("no person to look up", ACCOUNT_SCRIPT,
                  [], 2, "--person"),
                 ("no such prep", REPORT_SCRIPT, [
                  "--prep", "Jane-Doe_26-01-01"], 1, "run init_prep.py first"),
                 ("find for no prep", FIND_SCRIPT, [
                  "--prep", "Jane-Doe_26-01-01"], 1, "run init_prep.py first"),
                 ("identities that aren't JSON", IDENTITIES_SCRIPT, ["--prep", "Jane-Doe_26-01-01"], 1,
                  "the input isn't JSON"),
                 ("a feedback that isn't JSON", SUMMARY_SCRIPT, ["--prep", "Jane-Doe_26-01-01", "--of", "self"], 1,
                  "the input isn't JSON"),
                 ("a notes reading for no prep", NOTES_SCRIPT, ["start", "--prep", "Jane-Doe_26-01-01"], 1,
                  "run init_prep.py first"),
                 ("a Slack summary that isn't JSON", SLACK_SCRIPT, ["submit", "--prep", "Jane-Doe_26-01-01"], 1,
                  "the input isn't JSON")]
        for name, script, args, expected_code, expected in cases:
            with self.subTest(name):
                code, out, err = self.run_script(
                    script, *args, stdin="{not json")
                self.assertEqual((code, out), (expected_code, ""))
                self.assertIn(expected, err)


if __name__ == "__main__":
    unittest.main()
