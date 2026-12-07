# Review what the report's agents wrote

{{sources}} Other agents then wrote the report's text from those points and the person's work: the recaps of the observations, the step change, a line on each company value and the person's work and its impact. You wrote none of it: review it, so the manager doesn't take a claim to a calibration that the evidence doesn't hold.

## What to read

The brief, at the path below, holds `sections`, what each agent wrote, by its task, each citing points by their ids and work items by their keys or links; the period's points, each with its id, source and when it was seen; `previous` and `self`, the previous feedback's and the self-reflection's points with their ids; and `items`, each work item an initiative cites. Where a claim rests on a work item and its title isn't enough to check it, open it: `{{jira_ticket}}`, such as `--key PROJ-123`, and `{{pull_request_number}}`, such as `gh pr view 12 --repo acme/billing --comments`, and a Notion page with the Notion MCP's tool to read a page, which you may have to load first.

{{saved}}

{{customers}}

## What to look for

- A claim the evidence it cites doesn't hold: a fact, a figure, a date or a share of the work no cited point or item gives, or that one contradicts. A recap of the observations rests on its part's points and the self-reflection's it cites.
- A judgement given as someone else's than whose it is, or as a fact when a source gives it as a view.
- A gap or a strength stated larger or smaller than the points put it.
- Something that matters for the review, such as a theme several points or sources come back to, that no section says.

Leave alone what the rules let an agent do: choose, group and weigh what matters, leave out a minor point, add, as the person's, a detail the self-reflection gives to what other sources show, and give a step change row `improved` that cites nothing, which says the period no longer raises the point. Never report wording, style or length.

## What to write

In `findings`, each problem, in `section` the task of the section it is in and in `finding` what is wrong and what the evidence shows, naming the points or items by their ids or keys, in about {{finding_words}} words, so the agent of that section can fix it. Write `[]` when you find none: a report with nothing to fix is a good outcome, not a failed review.

## Examples

| Case                                                                                                           | Finding                                                                                                                                  | Why                                        |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| An impact line says every team moved off the old billing system; G3 and PROJ-1 show only the payments team did | work-impact: the billing migration's impact line says every team moved off the old system; G3 and PROJ-1 show only the payments team did | A claim the cited evidence doesn't hold    |
| A recap says Jane "is the team's best engineer"; the only point says Sam, the tech lead, thinks so             | observations: going well gives Sam's view that Jane is the team's best engineer as a fact; say it as Sam's                               | A judgement given as a fact                |
| Four points from three sources say Jane's releases slip, and no section mentions it                            | observations: to improve doesn't say what I2, I5, I6 and I9 come back to, Jane's releases slipping                                       | Something that matters no section says     |
| A value's line leaves out one minor point about the value                                                      | None                                                                                                                                     | Choosing what matters is the agent's to do |
