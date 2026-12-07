"""Prepares everything a prep's report needs before its summaries are written: builds data.json, then the four briefs, then the tasks, in the order the report shows what they write: the one that writes the observations' recaps, the one that writes the step change, the one that weighs the company values and the one that writes the work and its impact, in the period and earlier.

Everything the report is built from was gathered in the steps before, so
what is left is the model, the briefs and the tasks. Each stays a module of
its own, build_data.py's and make_brief.py's, testable and rerunnable alone;
this only saves the agent running them in order. The tasks are
independent subagents', as their rules and examples are long: each protocol
holds its own, and each agent reads only its brief, while the work and its
impact's agent, where it needs to, opens the links in it.
"""
import argparse
import json
import os

from build_data import build_data
from common import (FOLDER_NAME, MAX_EARLIER_BULLETS, OBSERVATIONS_BRIEF, OBSERVATIONS_SHAPE, OBSERVATIONS_TASK, PROTOCOL,
                    STEP_CHANGE_BRIEF, STEP_CHANGE_SHAPE, STEP_CHANGE_TASK, VS_VALUES_BRIEF, VS_VALUES_SHAPE, VS_VALUES_TASK,
                    WORDS, WORK_IMPACT_BRIEF, WORK_IMPACT_SHAPE, WORK_IMPACT_TASK, agent_tasks, fill_protocol, link_commands,
                    prep_dir, script_command, read_json, submit_section, work_folder, write_task_file)
from make_brief import write_briefs
from reading import person_section
from set_step_change import set_step_change


def prepare(prep):
    """Build the prep `prep`'s data.json, then its briefs, then write the
    observations' task, the step change's, or, with no previous feedback,
    record the step change as null, VS Values' and the work and its
    impact's; returns {briefs, tasks}: the briefs' paths and the lines that
    hand the tasks out, 'Task observations: <path>', 'Task step-change:
    <path>', 'Task vs-values: <path>' and 'Task work-impact: <path>'."""
    data = read_json(build_data(prep))
    briefs = write_briefs(prep)
    # Null needs no judgement: no agent is started to write it.
    if not data["previous"]:
        set_step_change(prep, None)
    texts = [(name, section_task(prep, name)) for name in agent_tasks(data)]
    tasks = [write_task_file(work_folder(FOLDER_NAME, prep, name), name, text)
             for name, text in texts]
    return {"briefs": briefs, "tasks": tasks}


def section_task(prep, name, review=None):
    """The text of the step 6 task `name` of the prep `prep`, from its brief,
    with, when `review` names them, the problems a review found in its
    answer."""
    # The work and its impact's agent may open the items the brief lists.
    brief, words, script, answer = {
        OBSERVATIONS_TASK: (OBSERVATIONS_BRIEF, {"recap_words": WORDS["recap"], "context_words": WORDS["context"]},
                            "set_observations.py", OBSERVATIONS_SHAPE),
        STEP_CHANGE_TASK: (STEP_CHANGE_BRIEF, {"step_change_words": WORDS["step_change"]},
                           "set_step_change.py", STEP_CHANGE_SHAPE),
        VS_VALUES_TASK: (VS_VALUES_BRIEF, {"vs_value_words": WORDS["vs_value"]}, "set_vs_values.py", VS_VALUES_SHAPE),
        WORK_IMPACT_TASK: (WORK_IMPACT_BRIEF, {"work_impact_words": WORDS["work_impact"],
                                               "work_impact_line_words": WORDS["work_impact_line"],
                                               "earlier_work_words": WORDS["earlier_work"],
                                               "max_bullets": MAX_EARLIER_BULLETS, **link_commands()},
                           "set_work_impact.py", WORK_IMPACT_SHAPE)}[name]
    return task_text(prep, name, words, os.path.join(prep_dir(prep), brief), script, answer, review)


def task_text(prep, name, words, brief, script, answer, review=None):
    """The text of the task `name` of the prep `prep`: its protocol, filled
    with `words`, the person, the brief at `brief`, with `review`, what a
    review found in its answer, and how to submit `answer`, its shape, with
    `script`."""
    command = f"{script_command(__file__, script)} --prep {prep}"
    return "\n\n".join([fill_protocol(PROTOCOL, name, words), person_section(prep), f"## The brief\n\n{brief}",
                        *([review] if review else []), submit_section(command, answer)])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build the prep's data.json from what was gathered, then its briefs, observations_brief.json, "
        "step_change_brief.json, vs_values_brief.json and work_impact_brief.json, then the tasks: the one that writes "
        "the recap of each table of observations, the one that writes the step change from the previous feedback, "
        "the one that writes a line on each company value and the one that writes the person's work and its impact, "
        "in the period and earlier.",
        epilog="Prints one line of JSON: briefs, the four briefs' paths, and tasks, the lines that hand the "
        "tasks out, 'Task observations: <path>', 'Task step-change: <path>', 'Task vs-values: <path>' and 'Task "
        "work-impact: <path>'. With no "
        "previous feedback, the step change is recorded as null and has no task.")
    parser.add_argument("--prep", required=True,
                        help="the prep's folder, <Person>_<YY-MM-DD>, as init_prep.py printed it")
    args = parser.parse_args(argv)
    print(json.dumps(prepare(args.prep), ensure_ascii=False))


if __name__ == "__main__":
    main()
