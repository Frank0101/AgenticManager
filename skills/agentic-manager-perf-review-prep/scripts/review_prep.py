"""Reviews a prep once its report passes its checks: start writes the review's brief and task, fix writes again the task of each section the review found problems in, with them.

An agent that wrote none of the report reads what the agents wrote against
the points and items they cite, which no script can judge. What it finds
goes back to the agent of that section, with its answer, to fix and keep
the rest; the review runs once, so it never loops.
"""
import argparse
import json
import os

from common import (DATA, FOLDER_NAME, PERSON, REVIEW_BRIEF, REVIEW_CONTENT, REVIEW_SHAPE, REVIEW_TASK, WORDS, agent_files,
                    link_commands, prep_dir, read_json, work_folder, write_prep_file, write_task_file)
from make_brief import build_review_brief
from prepare_report import section_task, task_text


def start(prep):
    """Write the prep `prep`'s review_brief.json, from its person.json,
    data.json and what each step 6 agent wrote, then the review's task;
    returns {brief, task}: the brief's path and the line that hands the task
    out, 'Task review: <path>'."""
    folder = prep_dir(prep)
    person, data = (read_json(os.path.join(folder, name))
                    for name in (PERSON, DATA))
    contents = {task: read_json(os.path.join(folder, name))
                for name, task, _ in agent_files()}
    brief = write_prep_file(
        prep, REVIEW_BRIEF, build_review_brief(person, data, contents))
    text = task_text(prep, REVIEW_TASK, {"finding_words": WORDS["finding"], **link_commands()}, brief,
                     "set_review.py", REVIEW_SHAPE)
    return {"brief": brief, "task": write_task_file(work_folder(FOLDER_NAME, prep, REVIEW_TASK), REVIEW_TASK, text)}


def fix(prep):
    """Write again the step 6 task of each section of the prep `prep` its
    review_content.json found problems in, in the order the report shows
    them, each with what was found and the path of its answer; returns
    {tasks}, the lines that hand them out, none when nothing was found."""
    folder = prep_dir(prep)
    findings = read_json(os.path.join(folder, REVIEW_CONTENT))["findings"]
    tasks = []
    for name, task, _ in agent_files():
        found = [finding["finding"]
                 for finding in findings if finding["section"] == task]
        if found:
            review = ("## What a review found\n\nA review of the report found these problems in your answer, at "
                      f"{os.path.join(folder, name)}, which you read beside the brief. Start from that answer: fix "
                      "each problem, by the rules above, and keep the rest as it is.\n\n" + "\n".join(f"- {text}" for text in found))
            tasks.append(write_task_file(work_folder(FOLDER_NAME, prep, task), task,
                                         section_task(prep, task, review)))
    return {"tasks": tasks}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Review the prep's report: start writes review_brief.json and the review's task; fix, once "
        "the review is recorded with set_review.py, writes again the task of each section it found problems in, "
        "with them.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("start", "write the review's brief and task; prints {brief, task}"),
                       ("fix", "write the tasks of the sections the review found problems in; prints {tasks}, "
                        "empty when it found none")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--prep", required=True,
                             help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")
    args = parser.parse_args(argv)
    print(json.dumps((start if args.command == "start" else fix)
          (args.prep), ensure_ascii=False))


if __name__ == "__main__":
    main()
