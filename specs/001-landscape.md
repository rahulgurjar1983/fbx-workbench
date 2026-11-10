# Workbench spec 1: the landscape, a living picture of the whole system

Status: draft 2 (tier C: tooling, no product code), after one Codex round. From Rahul's request of 2026-11-10: "diagram
the end state of the system based on the spec … a living document … to visualize the state of
the project on an ongoing basis".

## Why

Each repo's README has a C4 diagram of what that repo is today, generated from its
`docs/workspace.dsl` by `check/repodocs.py` (fbx-common spec 2). Nothing shows the whole
system as the specs mean it to end up: the repos the platform plan adds (`fbx-settlement`,
`fbx-clearing`, `fbx-control`, `fbx-surveillance`, `fbx-reports`, `fbx-deploy`,
`fbx-release`), what each part reuses and what we write, who owns it, and how far each part
has got. A picture whose status is typed by hand goes stale the day it is drawn.

## 1. The model

- `docs/landscape.dsl` in this repo: one Structurizr workspace for the end state of specs 1 to 5
  and the platform plan, with people, outside systems, every fbx repo as a software system, and
  the containers inside the ones that have them.
- Every element that we own carries these properties; outside systems carry `fbx.reuse` and
  `fbx.link` only:

| Property | What it holds |
|---|---|
| `fbx.repo` | the GitHub repo it lives in, `owner/name` |
| `fbx.paths` | the paths in that repo that hold it, comma-separated; the status reads these |
| `fbx.spec` | the spec and section that define it, as a link |
| `fbx.owner` | `A: <one accountable person>; R: <who does it>`, then any further `role: who` parts; exactly one `A` |
| `fbx.reuse` | the existing projects it is built on, or `None` |
| `fbx.build` | what we write ourselves, and why nothing existing does it, or `Nothing` |

- Every relationship carries what flows (the description) and how (the technology); both are
  required.

## 2. The status is measured, never typed

`check/landscape.py status` works each element's status out from GitHub, at the moment it runs:

Status is evidence that code is on main, not proof that a part is complete: the page says so,
and shows each element's open issues beside it.

1. **Built**: the repo exists and every path in `fbx.paths` is on its default branch.
2. **Partly built**: some paths are there and some are not.
3. **In progress**: no path is there yet, but an open pull request in the repo adds or modifies a
   file under one (a pull request that only removes files does not count).
4. **Proposed**: none of the above, including a repo that does not exist yet.

A path is matched as a prefix, so `crates/fbx-io` covers everything under it. Every GitHub call
is authenticated with the token in the environment (`GH_TOKEN`, scope `repo`). Only a 404 on a
repo or a path counts as absence; any other answer (403, a rate limit, a 5xx, a timeout) stops
the run with the call that failed, so an error never reads as "proposed". Pull-request file
lists are read in full (paged).

It also reads each `fbx.spec` link: **approved** if the file is on the repo's default branch,
**draft** if only an open pull request has it. An element whose spec link answers 404 is an
error, so a moved spec cannot leave a dead link. The run prints the commit of every repo it
read, so a page can be traced to the state it shows.

## 3. The page

`check/landscape.py render --out <file>` writes one HTML page:

- a Mermaid diagram of the landscape, one box per element grouped by repo, coloured by status,
  each edge labelled with what flows;
- a table with a row per element: status, repo link, paths, spec (approved or draft), owner,
  reused projects, what we build, and the open pull requests that touch it;
- when it was made and the commit of each repo it read.

The page is published as a claude.ai artifact at one fixed address, so Rahul's link always shows
the latest run. `render` also writes `status.json` (each element's status and the repo commits
read), published beside the page; the next run reads the published one back to say what moved. The HTML is not kept in git (product repos hold only the product, and this repo
keeps no generated files).

## 4. The skill

A Claude Code skill, `fbx-landscape`, kept in this repo at `skills/fbx-landscape/SKILL.md` and
linked into `~/.claude/skills/`: it runs `status` and `render` and republishes the artifact,
then says what changed since the last run (elements whose status moved). Running it is how the
page is kept current: after each merge, or on a schedule.

## 5. Checks

`check/landscape.py check` (and CI's docs job) fails when: the DSL does not validate in the pinned
Structurizr image; an owned element lacks a property of section 1 or has it empty; `fbx.owner`
has no `A:` or more than one; a `fbx.repo` is not `owner/name`; a `fbx.spec` or `fbx.link` is not
an https URL; or a relationship lacks its description or technology. The status rules of section 2 are unit-tested
on recorded GitHub answers, with no network.

## Build or buy

- **Structurizr DSL and CLI** (C4 model; https://docs.structurizr.com/dsl): used. Every repo's
  model is already Structurizr, `repodocs.py` already runs the pinned image, and its `export
  -format json` gives the model as data, so nothing parses the DSL by hand.
- **Mermaid** (https://mermaid.js.org): used for the picture, as the READMEs already do; the page
  loads it from cdnjs, pinned.
- **Backstage's software catalog** (https://backstage.io/docs/features/software-catalog/): owners,
  repos and lifecycle per component, which is close to section 1. Not used: it needs a server and
  a database to run and keep up, a `catalog-info.yaml` in every repo, and its lifecycle is typed
  by hand, which section 2 exists to avoid.
- **Structurizr Lite / site generator** (https://github.com/avisi-cloud/structurizr-site-generatr):
  renders a workspace as a site. Not used: it shows the model as written, with no status measured
  from GitHub, and needs hosting.
- **LikeC4** (https://github.com/likec4/likec4): a C4-style modelling language whose diagrams
  stay current with the model, exporting Mermaid among others. Not used: every repo's model is
  already Structurizr DSL, which `repodocs.py` checks against the repo, so a second language would
  split the models; and it too shows the model as written, with no status from the repos.
- **IcePanel** and similar hosted C4 tools: paid, and status is typed by hand.
- **Structurizr's own renderers over an enriched export** (add status as tags to the JSON and
  render it in Structurizr Lite or on-premises): weighed. They need a running server to view,
  where the page here is one static file published as an artifact; the status rules would be
  ours either way.
- What we write: `check/landscape.py` (the status rules of section 2 and the page of section 3),
  because no tool found measures a component's status from the repos it names.

## Done when

1. `python3 check/landscape.py check` passes on the model and fails on each broken case of
   section 5 (tested).
2. The unit tests of section 2 pass on recorded answers: built, partly built, in progress (an
   added file), not in progress (a removal-only pull request), proposed, a missing repo, an
   approved and a draft spec, a dead spec link, and a 403 or 5xx that stops the run.
3. The page test renders recorded answers and finds every element's row with its status, repo
   link, spec state, owner, reuse and build, and every relationship as an edge.
4. `python3 check/landscape.py render --out /tmp/landscape.html` makes the page from live GitHub;
   the skill publishes it twice to the same address, and the second run reports what moved
   against the first's published `status.json`.

## Verify

| Claim | Command | Pass |
|---|---|---|
| Items 1 and 2 | `python3 -m unittest discover -s check -p 'test_landscape*.py'` | `OK`, exit 0 |
| The model validates and every element has its properties | `python3 check/landscape.py check` | `PASS`, exit 0 |
| The page renders from GitHub | `python3 check/landscape.py render --out /tmp/landscape.html` | `wrote /tmp/landscape.html`, exit 0 |
