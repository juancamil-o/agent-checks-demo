# agent-checks-demo

Two Claude Code agents check a scholarship assignment before any seat is given out. One checks the data other agencies send back. The other reads the selection code rule by rule. Scripts do the counting, Claude explains what the counts mean, and a person closes every alert.

**All data here is made up.** The city, the agencies and the 400 applicants do not exist. This is an open rebuild of a system I built at a public agency, whose code is private. Nothing in this repo comes from that system: the code, the data, the rules and the agencies were written from scratch.

## What it shows

- **One agent per control.** Each agent owns one question: can this agency's reply be trusted? Does the selection code do what the rules say?
- **Scripts count, Claude explains.** Every number comes from a Python script. Claude reads the counts, the agency's letter and the code, and says what they mean in plain words.
- **A person decides.** No alert closes itself. Claude never fills a decision column, and emails stay drafts.
- **Guardrails are configuration, not advice.** Claude Code's permission rules keep the data, the person-level detail and the answer key out of Claude's reach.
- **It is measured.** Problems are planted on purpose, and an answer key scores the agents. The example run below was made blind: the agents ran in a copy of the repo with no answer key in it.

## The story

A city gives 60 university scholarships in four programs. To know who qualifies, it asks four agencies to match its applicants against their records: the Residents Registry, the National Testing Board, the Social Benefits Registry and the Migration Office. Then R code, written by another team, decides who qualifies, gives points, ranks the applicants and assigns the seats.

Problems are planted in three of the four replies, in one of the files we sent and in the R code. The fourth reply is clean, to check for false alarms. The list of planted problems is the answer key in `eval/`.

## How it works

```mermaid
flowchart LR
  subgraph A1["Agent 1 · cross-checks"]
    R["Agency replies<br/>and the files we sent"] --> S1["checks/cross_checks.py<br/>hash, counts, IDs both ways,<br/>fields, duplicates, identity"]
    S1 --> C1["Claude reads the counts<br/>and the agency's letter,<br/>writes a note"]
  end
  subgraph A2["Agent 2 · code review"]
    K["R selection code,<br/>rules and catalog"] --> S2["Inventory and tests<br/>that count people"]
    S2 --> C2["code-reviewer subagent<br/>reads the code rule by rule"]
    C2 --> S3["Python replica reproduces R<br/>and measures each change"]
    S3 --> V["verify.py checks<br/>the subagent's work"]
  end
  C1 --> D["Decision sheet<br/>and email draft"]
  V --> P["Observations sheet<br/>and email draft"]
  D --> H(("A person<br/>decides"))
  P --> H
```

**Agent 1 · cross-checks** (`/cross-checks`). For each reply, the script checks the file's hash against the agency's manifest, the records that came back, the IDs in both directions (every ID returned was sent, every ID sent came back) and the values of each agency's key column. It also looks for requested fields that never arrived, empty columns, duplicates and birth dates that differ from ours. It checks our own sent files too. Claude reads `result.json` and the agency's letter, compares what the letter promises with what arrived, and writes a short note. Each reply gets a folder with its report, its decision sheet and an email draft. The rows behind each alert stay in `detail/`, which is never attached and never committed.

**Agent 2 · code review** (`/code-review`). The scripts list what each R script reads and writes, and run 15 tests on the outputs that count people. The `code-reviewer` subagent reads the code against the rules catalog, rule by rule and the other way round: what the code does that no rule asks for. It writes down the code's reading, and proves it by reproducing the R output exactly with a Python replica. Then it measures each difference: how many people would qualify or get a seat if that one value followed the rules. The orchestrator checks the subagent's work with `verify.py` before anything goes out. The team then answers «Finding» or «Not a finding» for each observation, and the script marks «Conflict» when two people disagree.

## Quick start

Python 3.10 or later. R is needed only for the test that compares the Python draw with R's, number by number.

```bash
pip install -r requirements.txt
```

```bash
python -m pytest
```

Run the scripts without Claude:

```bash
python -m checks.cross_checks --force
```

```bash
python -m checks.review.output_tests --code selection --catalog catalog/call-2026.yaml --tests catalog/call-2026.tests.py --out output/code-review/local
```

With Claude Code: open this folder, accept the trust dialog so `.claude/settings.json` applies, and run `/cross-checks` or `/code-review`.

To rebuild the made-up data, run `python data/generate.py`: the same seed always gives the same files. Running the R code again (`cd selection && Rscript run_all.R`) changes the draw, because the code takes its seed from the date. That is one of the planted problems.

## The example run

Everything in `output/` comes from one run on 26 December 2026, with Claude Code 2.1.358 and `claude-sonnet-5-6`, headless. It ran in a copy of the repo without `eval/`, `tests/` and `data/generate.py`, so the agents could not see the answer key:

```bash
claude -p "Use the code-review skill to review the selection code in selection/. ..." \
  --model sonnet --permission-mode dontAsk --settings .claude/settings.json \
  --allowedTools "Read" "Glob" "Edit(./output/**)" "Write(./output/**)" "Skill" "Agent"
```

The runs also had a clean environment, no MCP servers and only the project's settings. The cross-checks run took about a minute and the code review about three. To repeat it blind, leave this README out of the copy too: it names one planted problem. The only thing added by hand is `output/code-review/2026-12-26/responses/`: two made-up reviewers' answers, to show how decisions come back.

| Output | What it holds |
|---|---|
| [`output/cross-checks/summary.md`](output/cross-checks/summary.md) | 5 alerts and 3 reviews waiting for a decision, nothing on the clean reply, and a note per reply |
| [`output/outbox/`](output/outbox/) | One email draft per reply. The attachments are only the report and the decision sheet |
| [`output/code-review/2026-12-26/send/report.md`](output/code-review/2026-12-26/send/report.md) | 11 observations, each with what the code does, what the rules say and what it changes, measured |
| [`output/code-review/2026-12-26/questions.md`](output/code-review/2026-12-26/questions.md) | What the rules document leaves open, and what each reading would change |
| [`output/code-review/2026-12-26/score.md`](output/code-review/2026-12-26/score.md) | The review scored against the answer key |

## How we know it works

| Claim | How it is checked | Result |
|---|---|---|
| The cross-checks script finds every planted problem, and only those | pytest, against `eval/planted_cross_checks.yaml` | All 8, with their IDs. No alert on the clean reply |
| A new run keeps the IDs and the person's decisions | pytest | Same IDs, decisions kept |
| The Python replica repeats R's draw | pytest, against R itself | Equal, bit for bit, on 1,500 numbers |
| With the code's reading, the replica reproduces the R output | pytest, and SIM-00 in the review | Nobody changes |
| Each planted code problem changes who gets a seat | pytest | All 7 that can change the list do |
| The code reviewer finds the planted problems | `eval/score_review.py`, on the blind run | All 8, with the right effect category for each. 3 more observations that nobody planted, all true |
| The subagent's work holds up before it goes out | `checks/review/verify.py` | 7 of 7 checks pass |
| Claude never opens a data file | Deny rules in `.claude/settings.json`, checked by pytest, and the run's log | No read of the data, `detail/` or the answer key |

## Guardrails

| Rule | How it is enforced |
|---|---|
| Claude never reads the data, the person-level detail or the answer key | Deny rules for Read, Grep and the usual shell readers (`cat`, `head`, `grep`…) |
| Claude never changes the inputs | Deny rules for edits in `data/`, `selection/`, `rules/`, `catalog/` and `config/` |
| Claude runs only the check scripts | The allow list holds only `python -m checks.…`. Headless, `dontAsk` mode denies everything else |
| No alert closes itself | Claude never writes in `decisions.csv` or `responses/`. `verify.py` rejects a filled decision column |
| Nothing people read names a person | `cross_checks.py` holds back a note that names someone. `verify.py` rejects a matrix, observation or question that does |
| Nothing leaves without a person | Emails are drafts. `git push` is denied |

## What did not work, and limits

- **Instructions were not enough.** In the first headless runs, Claude opened data files and `detail/` rows to check things, although `CLAUDE.md` said not to. Those runs were thrown away. The deny rules above come from them, and a test checks that they stay.
- **Permission rules cover Claude's tools, not the scripts.** That is the design: the scripts read the data and write counts. A shell command that Claude Code does not know as a reader is not in the deny list. In headless runs, `dontAsk` mode stops it; interactively, Claude Code asks first.
- **One file can hold an applicant ID.** `code_reading.yaml` copies the values the R code hard-codes, including two manual exclusions, so the replica can reproduce the output. It goes to no one, and the simulations record how many people were excluded, not who.
- **Untrusted folders.** In a folder that Claude Code has not trusted, it ignores the project's allow rules. Headless runs pass `--settings .claude/settings.json`.
- **The key and the problems share an author.** A blind run measures the agents against problems I planted. The 3 observations nobody planted are the closest this demo gets to unknown problems.
- **One run, one model.** Variation across runs is not measured.
- **The rules catalog is a draft**, written by hand from the rules document.

## Decision log

1. **Scripts count, the model explains.** The data never reaches the model, and every number can be computed again. The model does what a script cannot: compare a letter with a file, or explain a line of R.
2. **Observations with a measured effect, not grades.** The effect category comes from a count: changes who gets a seat, changes who qualifies, no effect on the list, reproducibility, missing information or clarity. The team decides what is a finding.
3. **One folder per reply, with IDs that never change**, so each email carries only its own case and decisions survive every run.
4. **Permission rules keep the data away from the model**, after the first run showed that instructions alone did not.
5. **The subagent writes JSON, and a script writes the CSV**, so no CSV is written by hand and the decision columns always start empty.
6. **The example run is blind**: a copy without the answer key, so the score means something.

## Repo map

```
.claude/              skills, the code-reviewer subagent and the permission rules
checks/               the scripts that count: cross_checks.py and review/
catalog/              the rules catalog (YAML) and the tests on the outputs
config/agencies.yaml  how each agency answers
data/                 made-up applicants, the files we sent, the requests and the replies
selection/            the R selection code by «another team», with its inputs and outputs
rules/                the call's rules document
eval/                 the answer key and the scorer, which the agents may not read
output/               the example run
tests/                pytest
```

## License

MIT. See [LICENSE](LICENSE).
