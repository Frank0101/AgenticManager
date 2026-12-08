# AGENTS.md

## Rules that always apply

For you, working in this repo, whatever the task. This file, with the [archetypes](#archetypes) it is split into, is for building the skills: whoever installs them doesn't have it, even though you have it while you run them here, so every rule an agent needs while running a skill is stated in that skill.

### Data and config

- **Never read or display secrets.** Settings in the user's config can hold secrets, such as tokens, and anything the agent reads can end up in the chat. Never read the config file directly: use a script or a helper from the library (see [Utilities](#utilities)), and never write one that prints settings from the config. Refer to a setting by name, for example "using your `api-token`", and never display a secret in the chat, in output or in files.
- **Never change the developer's config.** The one exception is creating it when it's missing: you may ask whether to create it from the template and, only if the developer explicitly approves, create it with `check_config.py --init`. For any other problem, tell the developer how to fix it.
- **Keep the developer's config out of the repo.** Skills run here read the developer's config (`~/.config/agentic-manager/config.json`) as they do anywhere else, but nothing from it may end up in tests, examples or code, not even as assumptions about which sources are enabled.
- **Never put secrets or internal data in this repo.** Skills are often based on real work cases. Keep real names, ticket numbers, project keys, URLs, channel names, messages, documents and credentials out of skills, examples, tests and commit messages; use made-up examples such as `PROJ-123` or `acme`. Anything specific to a team belongs in the user's config, as a setting. Before committing, check the diff for anything that came from a real case.

### How to work

- **A check is a guardrail, never the goal.** When a check fails, do the work it protects. Never change, relabel, reword or fill in anything only so that the check passes, never loosen a check that reports open work to let the work through, and never write a value you can't stand behind. Change a check only for a case it gets wrong: say so and show the case.
- **Choices about scope belong to the user.** Never decide on your own to skip a step a skill requires or to treat a topic as out of scope. Ask, at the step the skill sets for it, such as when the work first reaches a topic whose place in the scope is open, and record their answer where the skill asks for it; until they answer, the work stays open. How deep to go is not such a choice: the user asks for the work because they don't know those details, so a skill states how much evidence is enough, and reports what it left out instead of asking. Whatever you can do yourself, do.
- **A run that differs from the last isn't a defect.** Skills run on an LLM, so wording, choices and depth vary from run to run. Change a skill after a run only for a mechanical error or a rule it broke, with the lightest change that fixes it, such as a sentence, never with a script or a check that steers the agent's path where no run missed anything.
- **Record decisions in the repo.** When the developer settles how the skills or this repo should work, write it in the repo, not only in an agent's local memory, so it applies on every machine and to every agent: in AGENTS.md when it is a rule for building every skill; one an agent needs while running a skill goes in each skill it applies to, in its SKILL.md and scripts. AGENTS.md names no skill but the shared library, and describes no other skill's files or scripts; its rules and examples stay general.
- **Generate lists of what exists, never keep them by hand.** A list of things that live in the repo or the output folder, such as examples or the code's modules and functions, is built by a script from the things themselves, each describing itself (a `description.md`, a header comment, a docstring), so it can't go stale and adding or removing one needs no other edit. The exceptions are tables written for people, README.md's table of skills and the library SKILL.md's tables of groups and channels: they are kept by hand, and tests check that they match what exists.
- **Reuse before you write code.** Before you write or change code in a skill or the library, print the code map (see [Utilities](#utilities)) and search the code itself, so you use or extend what exists instead of writing it again. Search for any helper, constant or pattern, such as a regular expression, before writing one: the map lists public functions only, and a private one, or one inside a single script, may already do the job. Make such a one public in the library or the skill's shared module, with a docstring, rather than writing another, and move a skill's helper that another skill could use to the library rather than copying it.

### Tools

- **Never change the developer's installed skills** (`~/.agents/skills`, `~/.claude/skills`, `~/.codex/skills`).
- **Never run `npx skills` from inside this repo.** The `skills` CLI has a bug: `remove -g` also deletes `<current folder>/.agents/skills/<skill>`, and here that's a symlink to `skills/`, so it deletes the skill's source. Run it from another folder.

## Layout

```text
skills/<skill>/          one folder per skill
  SKILL.md               instructions the agent follows
  scripts/               optional helper scripts
  protocol/              optional: the instructions a script hands an agent as its task, with
                         shared parts filled in by the library's protocol.py
  examples/              optional: the examples the skill ships with
skills/agentic-manager-utils-lib/
  agentic_manager/       Python package with the helpers shared by all the skills:
                         their scripts import it
archetypes/              the kinds of skill, each a file with the pattern its skills follow
                         (see Archetypes)
tests/<skill>/           tests for that skill, mirroring skills/: unit tests per script or
                         module (test_<module>.py) and end-to-end tests (test_e2e_*.py)
tests/repo/              checks of the repo's own integrity: every module and listed
                         function says what it is for, briefly, every module reads
                         top-down, every name a skill's shared module imports is
                         used, every script answers --help, every link to a
                         section in AGENTS.md and each SKILL.md reaches a heading,
                         README.md's table lists every skill with its archetype, a
                         run's folders and document take the library's names, every
                         skill has what its archetype requires, every skill's
                         prerequisite runs the config check its frontmatter
                         pre-approves, and every skill runs only when called by its
                         name
tests/run.py             runs every skill's tests, each skill in its own process (its own
                         tests are in tests/runner/)
.claude/skills  ─┐       symlinks to skills/, so the skills load when you run
.agents/skills  ─┘       Claude Code or Codex inside this repo
```

The symlinks let you use the skills while you build them. Edits to a skill apply to the next agent session; a running session keeps the instructions it already loaded. If the skills are also installed globally (`~/.claude/skills`, `~/.agents/skills`), a session here may load the installed copy instead of the one you're editing, so a change you test may not be the one that runs.

## Utilities

Skills named `agentic-manager-utils-*` are utilities: other skills use them, the user doesn't invoke them. At the moment there is one, `agentic-manager-utils-lib`: the `agentic_manager` Python package under `skills/agentic-manager-utils-lib/agentic_manager/`, with the helpers shared by all the skills.

Skills must use the library: shared code goes in it and is used from there, never reimplemented or copied into a skill. It keeps only what any skill using the same tool or the config would need, such as the Jira client and helpers for Jira keys and timestamps; choices that belong to one skill, such as which issue fields it fetches, stay in that skill.

The code map, printed by `python3 skills/agentic-manager-utils-lib/agentic_manager/code_map.py [--skill <skill>]`, lists every module of the library and of each skill's scripts with what it is for, and the functions and classes other code may use, each with what it is for, taken from the first sentence of header comments and docstrings, and, for a skill with protocols, each shared part of them with the protocol files and scripts it lands in, worked out from the files. A module's header comment then says why it works that way, and a script's `--help` how to call it. The map is for whoever builds a skill, so no SKILL.md asks the agent running it to read it. When to print it, and how to reuse what it shows, is a rule that always applies (see [How to work](#how-to-work)).

`npx skills` installs each skill as its own folder, side by side, with no shared folder and no install step, so a script finds the library next to its own skill's folder, and the agent runs its modules by the same path. This relies on all the skills being installed together, which a normal install does; if the library is missing, a skill's prerequisite tells the user to reinstall every skill. To use it from a script:

- Add the library to the path before importing, as in this example, placed in the skill's shared module:

  ```python
  LIB_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                         "..", "..", "agentic-manager-utils-lib")
  sys.path.insert(0, LIB_DIR)
  from agentic_manager import config
  ```

- Use `realpath`, not `abspath`: Claude Code installs skills as symlinks to `~/.agents/skills`.
- In a skill with several scripts, the other scripts import the library's names from that shared module, so they don't depend on the order of their imports.

## The template

[config-template.json](skills/agentic-manager-utils-lib/agentic_manager/config-template.json), in the library, is the only definition of what's supported: every group, and every source with its settings. A source is named `<tool>-<channel>`, such as `jira-api`. The groups sit inside a `sources` object, so the config can hold settings that aren't sources, such as `output.root`, the folder skills write to.

Each tool appears in the template once, under the one channel it is reached through: a tool with an API source never gains an MCP one too. So a skill that needs "any enabled source of a group" is limited to the template's sources, each reached one way, and doesn't spell out channels.

A user's config may only contain what the template lists, but it may leave things out: a missing group or source counts as disabled, and a missing output setting as not set. So existing configs keep working when the template gains new sources or settings, and a skill works before the user has chosen an output folder.

### Adding a source or a group

- Add the source to [config-template.json](skills/agentic-manager-utils-lib/agentic_manager/config-template.json) under its group in `sources`, named `<tool>-<channel>` (channel `mcp`, `cli`, `api` or `fs`), with `"enabled": false`.
- Give each text setting a placeholder in angle brackets, such as `"<token>"`: the config check (see [Prerequisite, sources and permissions](#prerequisite-sources-and-permissions)) reports a placeholder as not filled in when the source is enabled. Give an optional list setting an empty list, `[]`.
- For a new group, also add it to the groups table in the library's [SKILL.md](skills/agentic-manager-utils-lib/SKILL.md#config-sources), and for a new channel, to its channels table. Tests check that both match the template.

## Where AI is used

AI-written content goes only where it needs judgment: it costs tokens, and it can come out differently on every run. Judgment is research, conclusions and prose; anything deterministic belongs in a script: fetching, arithmetic, classification by fixed rules, charts, fixed templates and formats, headings, table structure, links and anchors, file layout, diagram mechanics and checks.

So when a skill's output has numbers that must be right every time, such as a report, or a fixed template, scripts own everything mechanical, and the agent writes only the judgment text, in a small JSON file the generator reads. A checker script then validates the finished output against the data: prose rules alone don't stop a table drifting when it is edited by hand; a check that fails does. Scripts also prepare what the agent reads: a brief holding only the material for its parts, so it never joins raw files itself, and one command each to run the pipeline before and after its writing. The skill's instructions then cover only the judgment. In a finished document that mixes the two, every part the agent wrote, whether a section, a field or a table's column, is marked as such on its heading or label with the library's `ai_marked()`, so a reader tells judgment from what was generated from data and checked. When you move work from a skill's instructions into a script, the output must stay the same and keep its quality: compare the script's output with what the skill produced before.

### Model, views and checker

Skills that split the work this way follow a model-view approach, with the checker as a separate witness:

- **Model.** One script works out every fact the output needs, once, from the raw data, and stores it in a data file such as `data.json`: the basic records, such as events, and every fact derived from them, such as outcomes, flags and totals. A derived fact is computed there and nowhere else, including a fact that is a simple condition on events.
- **Views.** Everything that renders (tables, charts, commentary, a brief for the agent) reads the stored facts and never derives them again. When a view needs a fact the model doesn't hold, add it to the model, so every view agrees by construction.
- **Checker.** The checker recomputes figures from the model's most basic data (the events) independently of the views, and checks the stored derived facts against them, so a bug in the model can't pass by agreeing with itself. This is the one deliberate duplication.
- **Tests** follow the same split: the model's logic is tested on its own, with one table of cases; a view is tested against a model fixture, not by re-deriving the model's facts.

## Writing a skill

### Archetypes

Every skill follows one archetype, the kind of skill it is, whose pattern it follows: the steps it takes, in order, and the files and scripts they need. Each archetype is a file of [archetypes/](archetypes/), on top of the rules here, which apply to every skill:

- [Data report](archetypes/data-report.md): a document built from data the skill fetches or reads.
- [Research report](archetypes/research-report.md): a document built from research, with a ledger of what it found as its model.
- [Conversation document](archetypes/conversation-document.md): a document built from what the user gives in the conversation.

Archetypes differ where their work differs; a step that is the same in several, such as Start or Finish, takes the same name, scripts and form in each, and its file states it in the same words, with only what is the archetype's own added. An archetype's file adds only what is its own: a rule every skill follows stays here. An archetype applies [The shape of a skill](#the-shape-of-a-skill) to its kind: when the two disagree, the shape decides, and a change to a rule there is carried into every archetype it affects.

Before you change a skill, read its archetype's file, which README.md's table names. A skill declares its archetype in README.md's table of skills, where `tests/repo/` checks that it names one of these files and that the skill has what that file says its tests check. A new kind of skill gets a new archetype file before its first skill. When an archetype's file changes, update the checks `tests/repo/` makes for it in the same change, and the next refactoring brings every skill of that archetype in line with it. The library isn't a skill of any archetype.

### The shape of a skill

Every skill other than a utility starts with the prerequisite, step 1. A skill that produces a document then follows the rest of these steps. Each script step is one command, pre-approved in the frontmatter.

1. **Prerequisite:** run the library's `check_config.py` with what the skill needs (see [Prerequisite, sources and permissions](#prerequisite-sources-and-permissions)).
2. **Gather:** collect what the document is built from.
   - When it is a fetch of known data, scripts do it, build everything deterministic and write a brief holding only what the agent needs. A source only the agent can reach, such as an `mcp` one, it fetches itself, and a script records what the source gave. Each script prints one line of JSON on stdout (the paths the next step needs) and progress on stderr; on failure it exits non-zero with a message that says what to do.
   - When it is research, the agent does it and keeps its working notes in files, such as a ledger of sources and findings, written through `output_file.py` or a script of the skill that writes through the library. Scripts own what is mechanical about them: the folder, the skeleton, the allowed values and the structure check. They also answer the agent's lookups and print a brief of the notes for writing the document, so the agent doesn't read a notes file whole to research or write.
   - When that work is a long series of tasks a script hands out, the main agent coordinates and does none of the tasks itself, unless the skill leaves one to it. It gives each of the others to a fresh subagent, with only what the task holds, asks the user what only they can answer, confirms each answer was accepted and hands out the next. A fresh agent sees only its task, so each step stays independent of the work before it, and the main agent's context stays small over a long run.
3. **Write:** the agent produces only the parts that need judgment, as a JSON file written through `output_file.py`, or a script of the skill that writes through the library. The skill gives its schema, the rules for each part and their limits.
4. **Finish:** a script validates the agent's text field by field before generating anything, with errors that name the field to fix. Then it generates the document and runs its checker, printing only what needs action.
5. **Tell the user** it's ready, with a link. Don't recap what the document shows; add only a doubt about your own judgment that it doesn't show and, when what the run gathered can serve further work, such as other documents written from it, say so in one line. If its files went to a temporary folder, say so, and that setting `output.root` in the config keeps them.

Re-running a step regenerates its output. To change the document, edit the JSON and run Finish again; never edit generated files.

### Rules for skills

What a skill's instructions and scripts must do, on top of the rules that always apply.

#### Naming

- Put it in `skills/agentic-manager-<name>/SKILL.md`. The folder name and the frontmatter `name` must match. Name a skill after what it produces, not what it is, such as `agentic-manager-weekly-summary`, and name its output folder after the same thing in the plural, such as `weekly-summaries`, so a user finds a skill's files by its name.
- Add a new skill to every file that lists all the skills.

#### Prerequisite, sources and permissions

- Unless it's a utility, start the instructions with the prerequisite: run the library's `agentic_manager/check_config.py` with `--needs` and what the skill needs (its `--help` shows what it returns): any enabled source of a group, such as `workflow`, when it can work with whatever tool a team uses, a specific source, such as `jira-api`, when its steps only work with one tool, and any company setting it reads, such as `company.values`. A skill that reads sensitive data, such as what is written about people, adds `--sensitive`, so the user accepts a warning before it reads anything; which skills do is the developer's call. The check always prints `next_steps`, what the agent does in every case, from a missing config to a missing source, so every prerequisite reads the same and none explains the result; a skill adds after it only what it does with its sources, when that helps:

  ```markdown
  ## Prerequisite

  Run the config check, `python3 ${CLAUDE_SKILL_DIR}/../agentic-manager-utils-lib/agentic_manager/check_config.py --needs workflow github-cli`, pre-approved in the frontmatter, and follow its `next_steps`. If `python3` is unavailable, tell the user AgenticManager needs Python 3.14+ as `python3`; if the script is missing, tell them to reinstall every skill.
  ```

- If the skill runs its own scripts, pre-approve them in the frontmatter so Claude Code doesn't ask permission for each step, and tell the agent to call them by that same path: `allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/<script>.py *)`, one per script, separated by spaces. Never pre-approve a command that changes the user's config or anything outside the skill's own output; without the ` *`, a rule approves only the command exactly as written, as `check_config.py`'s does, so its `--init` still asks.
- Reach each enabled source's tool through its channel (`mcp`, `cli`, `api` or `fs`). Never hard-code a tool, URL or credential: the user's config decides what is available.
- Reach an `api` or `fs` source through a script that reads its settings with `agentic_manager.config.read_source()`, since the agent never reads them, and never pass a setting to a script on its command line. An `mcp` or `cli` source needs no settings, so the agent can use it directly, and a script can run a `cli` source's program once it has checked that the source is enabled.

#### The SKILL.md

- A SKILL.md runs in the order the agent works: the prerequisite, then the steps as they run, with reference material, such as rules and schemas, after the steps or where it is first needed. Sections every SKILL.md has come in the same order in each.
- Give examples of a judgment, in a SKILL.md or a task's protocol, as a table, a row for each case: the case, what to do with it and, unless it is plain, why, so the agent learns the rule from the rows side by side. A model to reproduce, such as a message to the user or the shape of a file, is a quote or a code block instead.
- State each rule once in the SKILL.md, where it belongs: a second sentence repeating it, or an exception to it elsewhere, is where the two drift apart. Prefer the simplest rule: reuse an existing cell, field or file before adding a column, a state or a marker.
- A SKILL.md doesn't repeat what a script tells the agent when it needs it, in its `help`, its errors or its output, such as a table's columns and allowed values, a command's arguments or the shape of its result. It says when to run each script, by its full pre-approved path, and keeps only judgment and what the agent needs before its first call, such as the shape of a file it writes from scratch and a value the script accepts without checking.
- A SKILL.md spells out its mechanical steps, but a step it leaves to the agent's judgment can need a script or a command it doesn't name, so every SKILL.md that runs scripts says once, where it introduces them, that a script's `--help` gives its commands and arguments.
- When a tool result is too large and saved to a file, the agent lists what it needs from it with the library's `agentic_manager/extract_saved.py`, never by reading it whole or writing code to pick it apart; pre-approve it in the frontmatter of a skill that may meet one.

#### Protocols

- Protocols share text through parts (`_name.md`), and each step sees only what makes sense for it, so a change lands in the one file that reaches just the steps it concerns. A part holds only what every one of its users needs, with the examples of the rule it holds; a rule that serves one step goes in that step's protocol, with its own examples. Before you add or move a rule, print the code map to see which steps a part reaches, and put the rule where it reaches no step it doesn't concern. A protocol or part states its principles and rules first and its examples last; a file that holds two topics has a section for each, each with its rules, then its examples.

#### Scripts

##### Running on the user's machine

- Scripts use only the Python standard library and need Python 3.14+: skills have no install step, so nothing else can be relied on (a chart is drawn as SVG by hand). A program outside Python that a script runs on the user's machine, such as a browser that pictures pages, is the exception: it is a dependency, not a source, with no config entry. The skill says what it does without it, and the README lists it, with the version pinned, or, for one that updates itself, such as a browser, the version it was tested with. A program that comes with a source the skill requires, such as git with a source-control CLI, isn't a dependency: the source's own setup covers it.
- Never trade reliability for speed. Make fewer calls only where the result can't change, such as by batching calls or dropping a lookup that finds nothing the others miss, never by trusting a cached or summary value to skip a read: data that is quietly missing is worse than a slower run. Measure before optimising, and stop once the gain is small.

##### The module and its command line

- Every module starts with a header comment whose first sentence says what it is for, followed by the reasons for its rules: the decisions that justify the code, not what the code already says. What a script's commands and arguments are belongs in its `--help`, not here. Describe what the script does, not who calls it or how: a list of its callers goes stale whenever one changes.
- A module reads top-down, so an agent meets what it does before the details, with its functions grouped by what they serve. `tests/repo/` checks the order and says how to fix it.
- Every function or class other code may use has a docstring whose first sentence says what it is for: in the library, and in a skill's module without a `main`, every public one (top level, no leading underscore); in a skill's command, only those its other scripts import from it. The code map takes its descriptions from these first sentences, and `tests/repo/` fails when one is missing.
- Every script answers `--help` with what it does, its commands and what each argument is for.
- A script the agent feeds structured input, such as a JSON object or a row's cells, shows in its `help`, for every command that writes, the input's shape and a command to copy, with the input in a quoted here-document so nothing in it needs escaping; its error for a wrong input shows the same. The agent then never guesses a field's name or fights shell quoting.

#### Output folder, reruns and examples

- A skill that writes files gets its output folder from the library's `agentic_manager/output_folder.py`, never from code of its own: a script imports its `output_folder()`. When the agent writes a skill's files itself, it writes every file through the library's `agentic_manager/output_file.py`, never with its own file tools; pre-approve it in the frontmatter: `Bash(python3 ${CLAUDE_SKILL_DIR}/../agentic-manager-utils-lib/agentic_manager/output_file.py *)`. State near the top of the skill's instructions that its files go to the user's configured output root, or to a temporary folder if none is set.
- A skill that writes files declares the closed set of files its output folder holds, in three places that agree: an `expected_files` function in its `common.py`, a file tree in its SKILL.md, drawn from the skill's output folder down so it also shows the shared `_` folders beside the runs, and its final check, which fails on any other file (names starting with a dot, such as `.DS_Store`, are ignored), saying to keep working files in the agent's own scratch folder. The agent's working files go in its own scratch folder, never the output folder. The agent writes only the files its SKILL.md names; scripts write the rest. A set can depend on the run, such as optional outputs the user asked for, and the function then takes what it depends on. When a skill's files change, update the function, the tree, the check and their tests together.
- A run's folder lays out its files the same way in every skill, with the names the library's `output_folder.py` gives: the document is `<subject>_<kind>`, such as `Jane-Doe_Review_Prep.md`, by `document_name()`; what the document is built from but doesn't read directly is in `_raw/`: what the sources gave, as they gave it, and the steps between them and the document that are worth keeping, such as the list of conversations an agent found; the charts the document shows are in `_charts/`; the files the run reads and writes, such as the model and the agent's JSON, sit beside them. A `_` folder inside a run's folder belongs to the run, unlike one beside the runs.
- Running a skill again for the same subject on the same day starts from scratch. A skill that keeps a folder per subject names it after the subject and the day, and before it starts deletes only the folder it would build over, the one of the same subject and day; earlier days' folders stay, since they can't clash with the new one. A skill never reads what an earlier run left either, on the same day or an earlier one: it fetches or reads every source again, so a document is always built from fresh data and research, and nothing in the folder is hand-kept. A rerun replaces the earlier folder without a warning or a confirmation: the skill's instructions don't ask the agent to tell the user first.
- A folder of the user's own material that a skill keeps beside its runs, its name starting with `_`, such as approved examples or the user's images, isn't a run's leftovers: every run may read it, and no run deletes it.
- A skill whose output can serve as an example for later runs offers, at its handover, to keep it, and keeps it when the user says they're happy with it, within the same conversation. An example is a folder of its own, holding its files and a `description.md` that says what it is and why it was kept, and a script of the skill lists the examples for the agent, reading each folder's `description.md`, so adding or deleting an example is adding or deleting its folder.

#### Checks and AI-written text

- A rule the final check applies is also applied when the data is written, wherever the script that writes it can: one function in the skill's shared module, called by both, so the two can't differ. The final check keeps it, since a file can be written without the script. When you change such a rule, or any rule of a report, update its generator, its checker and the relevant tests together. A record that cites another must cite one that exists: the script checks once every record of the write is written, so records that cite each other are written together, and nothing ever points at a record that isn't there.
- A length given for AI-written text is room to articulate, never a quota. State it as an approximate target or an "at most", tell the agent to write fewer words when the point is simple or the evidence thin, and have a check flag only excess or a stub (far below the target, such as under a third), never brevity. A check that pushes the agent up to a minimum produces padding.
- Don't add guardrails for improbable cases, such as an agent writing fields from an older version of the skill: deal with them if they happen. A skill always assumes it runs from a clean state.

## Testing

### Principles

- A test that enforces a rule on the code, such as those in `tests/repo/`, fails with a message that says what to do, not only what is wrong. Such a rule is then not repeated in this file: the test speaks when it matters. Write it here as well only when fixing it after the fact would be costly, such as a choice that shapes how the code is built.
- Prove a change to a skill's logic with tests written for it, never by re-checking an output generated before the change, and never edit such an output to make it pass: it was built under the old rules and validates nothing.
- When the developer gives a reference output to match, it is the specification: change the skill until it produces what the reference has, without asking about each difference. Ask only when the reference is ambiguous or conflicts with a rule they stated, and then ask all the questions together.

### Running the tests

```bash
python3 tests/run.py                   # every skill; add -v to list each test
python3 tests/run.py <skill> ...       # only those skills
```

- After changing a skill, run its tests; after changing the library, run every skill's tests, since they all use it.
- Run the tests with Python 3.14+. `python3` on a machine can be an older one, and then the tests fail to import, for example with `unsupported operand type(s) for |`.
- Skill names contain hyphens, so `python3 -m unittest discover` doesn't find the tests; use `run.py`. It runs each skill's tests in their own Python process, so modules with the same name in different skills don't clash.

### Writing tests

- Every script or module gets unit tests in `tests/<skill>/test_<module>.py`, calling its functions directly. The shared library is a skill too: its tests go in `tests/agentic-manager-utils-lib/`.
- Tests that run a whole script, or several in a row, are end-to-end tests: name them `test_e2e_<what>.py`. Add them where a script's command line or output is a contract, or where scripts must fit together.
- Write cases that check the same thing the same way as one test over a table of cases, each in a `subTest`, rather than one test per case.
- Put data shared by several test files in a module not named `test_*`, such as `shared_fixture.py`.
- Run scripts with `HOME` pointed at a temporary folder holding the test's own config, and `TMPDIR` too when a script may fall back to the system temp folder, as the existing tests do.
- When you add a skill with scripts, add its test folder to `executionEnvironments` in `pyrightconfig.json`, with the skill's `scripts` folder in `extraPaths`, so editors resolve the tests' imports.

## Formatting

Python files are formatted with autopep8 and Markdown and JSON files with Prettier, both with their default settings, as the editor's Format Document does. Format the files you change. If the formatters aren't installed, run the copies bundled in the editor's extensions.

## Committing

Commit and push only when the developer asks, on the branch that is checked out, even if it is the default branch; create a branch or a pull request only when they ask for one.

A developer may keep rules for their own machine, such as how to commit, in an `AGENTS.local.md` at the repo root; it is gitignored. When it exists, follow it as well as this file.
