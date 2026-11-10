# fbx-workbench

## Purpose

Code that tests the fbx product repos (`fbx-exchange`, `fbx-ccxt`) from the outside: the tester
kit's harnesses, when they are built. Nothing here ships or runs in production. K6, ccxt's own
test suite, is product CI and lives in `fbx-ccxt`.

Plans, the tester kit, task cards and session notes are not kept in git. They live in the
Claude Doc "FBX Restart: Spec 1 and Proposal": https://claude.ai/artifact/KGaRgfDHtCKabYbUpBakoF.
This split is Claude's reading of Rahul's review of 2026-11-04 ("These repo is the wrong tool
for this job") and is for his approval.

- `audit/` holds the inputs behind the doc's Rust audit tab: the lint patch and the script that
  counts the findings. The raw clippy output is not kept in git. The `lint-audit` workflow
  makes it from the old repo at `4e8756c61`, with that commit's own toolchain and lock file,
  and keeps it as a run artifact.

## Use it

- **Run the lint audit:** see the Verify row below; it needs the one-off read token described
  after the table.
- **See the whole system:** the FBX Landscape page, https://claude.ai/artifact/NbDPu68Mxv7udxarBZgLBn,
  shows the end state of every repo, how the parts connect, who owns them, what is reused and
  what is built, with each part's status measured from GitHub (workbench spec 1). Refresh it
  with the `fbx-landscape` skill (`skills/fbx-landscape/SKILL.md`, linked into
  `~/.claude/skills/`); change it by editing `docs/landscape.dsl`.
- **Add a harness:** put it in its own folder, give it a Verify row, and add it to
  `docs/workspace.dsl` and `docs/raci.toml`; CI fails until the model names its workflow job.
- **CI:** every job runs on the fleet runner `fbx-workbench-m93p-3` (`[self-hosted, fbx-workbench]`)
  with no `setup-*` or cache action; `check/ci_tools.sh` provides uv, Python and the hash-checked
  repo-doc tools (workbench spec 2). Verify: `python3 check/ci_jobs.py && python3
  check/ci_jobs_selftest.py` gives two `PASS` lines, the second refusing 27 planted breaches.

## How it works

The diagrams and the Patterns, Roles and RACI tables below are generated from `docs/workspace.dsl` and `docs/raci.toml`; edit
those and run `python3 check/repodocs.py gen` (it needs Docker and `pip install cogapp==3.6.0 PyYAML==6.0.3 markdown-it-py==4.0.0`; see fbx-common spec 2).

<!-- [[[cog import repodocs; cog.out(repodocs.diagrams()) ]]] -->
### System Context View: fbx-workbench

What the workbench touches, and who uses it

```mermaid
graph LR
  linkStyle default fill:#ffffff

  subgraph diagram ["System Context View: fbx-workbench"]
    style diagram fill:#ffffff,stroke:#ffffff

    1["<div style='font-weight: bold'>Owner</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Rahul: sets direction,<br />approves specs, reviews each<br />milestone</div>"]
    style 1 fill:#ffffff,stroke:#444444,color:#444444
    2["<div style='font-weight: bold'>Builder</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Claude Code: writes the<br />specs, tests and code, and<br />runs the checks</div>"]
    style 2 fill:#ffffff,stroke:#444444,color:#444444
    3["<div style='font-weight: bold'>Reviewer</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Codex or DeepSeek: reviews<br />every push adversarially,<br />read-only</div>"]
    style 3 fill:#ffffff,stroke:#444444,color:#444444
    4["<div style='font-weight: bold'>fbatchex</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>The old repo, read-only,<br />audited at commit 4e8756c61</div>"]
    style 4 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    5["<div style='font-weight: bold'>FBX product repos</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>fbx-exchange and fbx-ccxt,<br />which the tester kit's<br />harnesses will drive</div>"]
    style 5 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    6["<div style='font-weight: bold'>Claude Doc</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>FBX Restart: Spec 1 and<br />Proposal; holds the plans,<br />the tester kit and the audit<br />tab</div>"]
    style 6 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    7["<div style='font-weight: bold'>GitHub</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Hosts the repo, its runs and<br />their artifacts</div>"]
    style 7 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    8["<div style='font-weight: bold'>Structurizr</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>The C4 model tool, run as a<br />pinned Docker image</div>"]
    style 8 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    9["<div style='font-weight: bold'>fbx-workbench</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Harnesses and audits that<br />test the product repos from<br />outside; nothing here ships</div>"]
    style 9 fill:#ffffff,stroke:#444444,color:#444444

    9-. "<div>Checks out, with a 7-day<br />read-only token</div><div style='font-size: 70%'>[git]</div>" .->4
    9-. "<div>Reads each part's paths, open<br />pull requests and specs</div><div style='font-size: 70%'>[GitHub API]</div>" .->7
    9-. "<div>Validates and exports<br />docs/landscape.dsl with</div><div style='font-size: 70%'>[Docker]</div>" .->8
    9-. "<div>Is published as an artifact<br />linked from</div><div style='font-size: 70%'>[claude.ai]</div>" .->6
    2-. "<div>Refreshes with the<br />fbx-landscape skill</div><div style='font-size: 70%'>[Claude Code skill]</div>" .->9
    2-. "<div>Writes the audit numbers into</div><div style='font-size: 70%'>[Claude Docs]</div>" .->6
    2-. "<div>Will test from outside,<br />through the tester kit</div><div style='font-size: 70%'>[harnesses]</div>" .->5
    1-. "<div>Reads and steers</div><div style='font-size: 70%'>[web]</div>" .->6
    3-. "<div>Reads each push and reports<br />findings</div><div style='font-size: 70%'>[read-only]</div>" .->7
    7-. "<div>Runs on each pull request and<br />main push</div><div style='font-size: 70%'>[GitHub Actions]</div>" .->9

  end
```

### Container View: fbx-workbench

What runs here

```mermaid
graph LR
  linkStyle default fill:#ffffff

  subgraph diagram ["Container View: fbx-workbench"]
    style diagram fill:#ffffff,stroke:#ffffff

    2["<div style='font-weight: bold'>Builder</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Claude Code: writes the<br />specs, tests and code, and<br />runs the checks</div>"]
    style 2 fill:#ffffff,stroke:#444444,color:#444444
    4["<div style='font-weight: bold'>fbatchex</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>The old repo, read-only,<br />audited at commit 4e8756c61</div>"]
    style 4 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    6["<div style='font-weight: bold'>Claude Doc</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>FBX Restart: Spec 1 and<br />Proposal; holds the plans,<br />the tester kit and the audit<br />tab</div>"]
    style 6 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    7["<div style='font-weight: bold'>GitHub</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Hosts the repo, its runs and<br />their artifacts</div>"]
    style 7 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    8["<div style='font-weight: bold'>Structurizr</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>The C4 model tool, run as a<br />pinned Docker image</div>"]
    style 8 fill:#eeeeee,stroke:#a6a6a6,color:#444444

    subgraph 9 ["fbx-workbench"]
      style 9 fill:#ffffff,stroke:#444444,color:#444444

      10["<div style='font-weight: bold'>Lint audit</div><div style='font-size: 70%; margin-top: 0px'>[Container: GitHub Actions, Python]</div><div style='font-size: 80%; margin-top:10px'>Runs clippy with the lint<br />patch over the old repo and<br />counts the findings</div>"]
      style 10 fill:#ffffff,stroke:#444444,color:#444444
      11["<div style='font-weight: bold'>Landscape</div><div style='font-size: 70%; margin-top: 0px'>[Container: Python]</div><div style='font-size: 80%; margin-top:10px'>check/landscape.py: the end<br />state of every repo in<br />docs/landscape.dsl, each<br />part's status measured from<br />GitHub, rendered as one page<br />that the fbx-landscape skill<br />publishes</div>"]
      style 11 fill:#ffffff,stroke:#444444,color:#444444
      12["<div style='font-weight: bold'>Docs check</div><div style='font-size: 70%; margin-top: 0px'>[Container: GitHub Actions, Python]</div><div style='font-size: 80%; margin-top:10px'>check/repodocs.py:<br />regenerates this README from<br />docs/workspace.dsl and<br />docs/raci.toml, and fails if<br />it is stale or misses part of<br />the repo</div>"]
      style 12 fill:#ffffff,stroke:#444444,color:#444444
    end

    10-. "<div>Checks out, with a 7-day<br />read-only token</div><div style='font-size: 70%'>[git]</div>" .->4
    11-. "<div>Reads each part's paths, open<br />pull requests and specs</div><div style='font-size: 70%'>[GitHub API]</div>" .->7
    11-. "<div>Validates and exports<br />docs/landscape.dsl with</div><div style='font-size: 70%'>[Docker]</div>" .->8
    11-. "<div>Is published as an artifact<br />linked from</div><div style='font-size: 70%'>[claude.ai]</div>" .->6
    2-. "<div>Refreshes with the<br />fbx-landscape skill</div><div style='font-size: 70%'>[Claude Code skill]</div>" .->11
    10-. "<div>Keeps<br />clippy-diagnostics.json.gz<br />and counts.txt as an artifact</div><div style='font-size: 70%'>[actions/upload-artifact]</div>" .->7
    2-. "<div>Starts by hand</div><div style='font-size: 70%'>[gh workflow run]</div>" .->10
    2-. "<div>Writes the audit numbers into</div><div style='font-size: 70%'>[Claude Docs]</div>" .->6
    7-. "<div>Runs on each pull request and<br />main push</div><div style='font-size: 70%'>[GitHub Actions]</div>" .->12
    12-. "<div>Validates the model and<br />exports the diagrams with</div><div style='font-size: 70%'>[Docker]</div>" .->8

  end
```

### Dynamic View: fbx-workbench

One lint audit run, step by step

```mermaid
graph LR
  linkStyle default fill:#ffffff

  subgraph diagram ["Dynamic View: fbx-workbench"]
    style diagram fill:#ffffff,stroke:#ffffff

    subgraph 9 ["fbx-workbench"]
      style 9 fill:#ffffff,stroke:#444444,color:#444444

      10["<div style='font-weight: bold'>Lint audit</div><div style='font-size: 70%; margin-top: 0px'>[Container: GitHub Actions, Python]</div><div style='font-size: 80%; margin-top:10px'>Runs clippy with the lint<br />patch over the old repo and<br />counts the findings</div>"]
      style 10 fill:#ffffff,stroke:#444444,color:#444444
    end

    2["<div style='font-weight: bold'>Builder</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Claude Code: writes the<br />specs, tests and code, and<br />runs the checks</div>"]
    style 2 fill:#ffffff,stroke:#444444,color:#444444
    4["<div style='font-weight: bold'>fbatchex</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>The old repo, read-only,<br />audited at commit 4e8756c61</div>"]
    style 4 fill:#eeeeee,stroke:#a6a6a6,color:#444444
    7["<div style='font-weight: bold'>GitHub</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Hosts the repo, its runs and<br />their artifacts</div>"]
    style 7 fill:#eeeeee,stroke:#a6a6a6,color:#444444

    2-. "<div>1. Starts the run</div><div style='font-size: 70%'>[gh workflow run]</div>" .->10
    10-. "<div>2. Checks out the pinned<br />commit with the read token</div><div style='font-size: 70%'>[git]</div>" .->4
    10-. "<div>3. Keeps the diagnostics and<br />the counts</div><div style='font-size: 70%'>[actions/upload-artifact]</div>" .->7

  end
```
<!-- [[[end]]] -->

<!-- [[[cog import repodocs; cog.out(repodocs.patterns()) ]]] -->
### Patterns

| Where | Pattern | Why |
|---|---|---|
| Lint audit | Reproducible audit | the run pins the old commit, uses that commit's own toolchain and lock file, and keeps its output as a run artifact, not in git |
| Landscape | Measured status | a part's status comes from the paths and pull requests it names on GitHub, never typed by hand |
| Docs check | Docs as code | the model and the RACI are files, and the README is generated from them |
<!-- [[[end]]] -->

## Who does what

<!-- [[[cog import repodocs; cog.out(repodocs.roles()) ]]] -->
### Roles

| Who | Kind | What it is | What is expected of it |
|---|---|---|---|
| Owner | Person | Rahul: sets direction, approves specs, reviews each milestone | Makes the 7-day read token for an audit run, and removes it after; Reviews the work at each milestone |
| Builder | Person | Claude Code: writes the specs, tests and code, and runs the checks | Writes a spec for each request, then failing tests, then the code; Keeps every check green, and the README current; Keeps plans out of git, in the Claude Doc |
| Reviewer | Person | Codex or DeepSeek: reviews every push adversarially, read-only | Reviews every push, adversarially and read-only; Ends with READY or NOT READY |
| Lint audit | Container | Runs clippy with the lint patch over the old repo and counts the findings | Reads the old repo only at the pinned commit, read-only; Gives the same counts on every run of the same commit |
| Landscape | Container | check/landscape.py: the end state of every repo in docs/landscape.dsl, each part's status measured from GitHub, rendered as one page that the fbx-landscape skill publishes | Shows every part of the end state with its status measured from GitHub, never typed; Stops with the failing call on any GitHub error, so an error never reads as proposed |
| Docs check | Container | check/repodocs.py: regenerates this README from docs/workspace.dsl and docs/raci.toml, and fails if it is stale or misses part of the repo | Runs on every pull request; Fails hard when a tool is missing |
<!-- [[[end]]] -->

<!-- [[[cog import repodocs; cog.out(repodocs.raci()) ]]] -->
### RACI

R does the work, A answers for it (one per activity), C is asked first, I is told after.

| Activity | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Run the lint audit | Builder, Lint audit | Builder |  | Owner |
| Grant and revoke the old repo's read token | Owner | Owner | Builder |  |
| Check a pull request | Docs check | Builder |  | Reviewer |
| Review each push | Reviewer | Builder |  | Owner |
| Refresh the landscape page | Builder, Landscape | Builder |  | Owner |
<!-- [[[end]]] -->

## Verify

Each harness adds its row here when it lands.

| What | Command | Expected |
| --- | --- | --- |
| This README is current, and the model and RACI cover the repo (fbx-common spec 2) | `python3 check/repodocs.py check` | last line starts `PASS`, exit 0 |
| The landscape's status rules and page (workbench spec 1) | `python3 -m unittest discover -s check -p 'test_landscape*.py'` | `OK`, exit 0 |
| The landscape model validates and every part has its properties | `python3 check/landscape.py check` (needs Docker) | `PASS the landscape model: …`, exit 0 |
| The landscape page renders from GitHub | `set -a; . ~/.config/fbx/env-host-gh.env; set +a; python3 check/landscape.py render --out /tmp/landscape.html --status-out /tmp/status.json` | `wrote /tmp/landscape.html`, exit 0 |
| Rust audit numbers | `gh workflow run lint-audit -R rahulgurjar1983/fbx-workbench --ref main`, then `gh run watch "$(gh run list --workflow=lint-audit -R rahulgurjar1983/fbx-workbench --limit 1 --json databaseId --jq '.[0].databaseId')" -R rahulgurjar1983/fbx-workbench --exit-status` | exit 0; the run summary contains `unique (lint, file, line, column) findings: 4630`; artifact `lint-audit` holds `clippy-diagnostics.json.gz` and `counts.txt` |

The job reads the private `fbatchex` repo, so it needs a read token first. Make a fine-grained
token on github.com (Settings, Developer settings, Fine-grained tokens): owner
`rahulgurjar1983`, only the `fbatchex` repo, Contents read-only, 7 days' expiry. Store it with
`gh secret set FBATCHEX_READ_TOKEN -R rahulgurjar1983/fbx-workbench --env old-repo-read`. The
`old-repo-read` environment takes runs from protected branches only, which here means `main`.
After the run, remove it with
`gh secret delete FBATCHEX_READ_TOKEN -R rahulgurjar1983/fbx-workbench --env old-repo-read`.
