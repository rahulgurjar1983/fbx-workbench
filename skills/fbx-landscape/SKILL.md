---
name: fbx-landscape
description: Refresh the FBX Landscape page, the end-state diagram of every FBX repo and part with each part's status measured from GitHub, and say what changed since the last run. Use when asked to update, refresh or show the landscape, the architecture diagram or the project's state, after a merge that builds a part, or on a schedule.
---

# fbx-landscape

The page lives at https://claude.ai/artifact/NbDPu68Mxv7udxarBZgLBn. Its model is
`docs/landscape.dsl` in fbx-workbench (workbench spec 1, `specs/001-landscape.md`); its status is
never typed by hand, `check/landscape.py` measures it from GitHub on every run.

## Refresh the page

1. Use a fbx-workbench checkout at its default branch's head (`git fetch` then `git switch --detach
   origin/main`; until PR #5 merges, its branch `feat/landscape`). Never edit the model as part of
   a refresh.
2. Load the token for one command only: `set -a; . ~/.config/fbx/env-host-gh.env; set +a`.
3. Fetch the last run's status: Artifact `read` with `url` = the page above and `path` =
   `status.json`; note where it was saved.
4. Run, with `$S` your scratchpad: `mkdir -p $S/landscape`, then
   `python3 check/landscape.py render --out $S/landscape/landscape.html --status-out $S/landscape/status.json --previous <saved status.json>`.
   It prints `wrote …` and one `moved <part>: <old> -> <new>` line per part whose status changed.
   Any exit other than 0 (1: the model fails its check; 2: a GitHub call or Structurizr failed)
   prints `FAIL …` lines: report them and stop; never publish a page from a failed run.
5. Publish: Artifact publish with `url` = the page above, `file_path` = the HTML, and `files` =
   `{"status.json": "$S/landscape/status.json"}`.
6. Tell the user the link and the `moved` lines (or that nothing moved), in a sentence or two.

## Change the model

When a spec adds, renames or drops a part, or a part moves repo: edit `docs/landscape.dsl` in a
fbx-workbench pull request. Every owned part needs `fbx.repo`, `fbx.paths`, `fbx.spec`,
`fbx.owner` (exactly one `A:`), `fbx.reuse` and `fbx.build`; every outside system `fbx.reuse`
and `fbx.link`; every relationship a description (what flows) and a technology (how).
`python3 check/landscape.py check` must print `PASS`, and
`python3 -m unittest discover -s check -p 'test_landscape*.py'` must print `OK`.
