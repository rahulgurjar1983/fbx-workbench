# Workbench spec 2: CI runs on the fleet

Status: approved by Rahul on 2026-11-10 ("Fleet runner", decision 1 of the 12-hour certification
plan, which named fbx-custody and fbx-workbench). It changes no harness.

## Why

GitHub has started no job on its own runners for this account since 2026-11-08 ("recent account
payments have failed or your spending limit needs to be increased"), so the `docs` check never
runs and PR #5 (the landscape) has no green check. Self-hosted jobs are not billed. fbx-exchange
(its spec 1f) and fbx-custody (its spec 1) moved to the fleet the same way.

Since 2026-11-27 the jobs run on the HP DL380 server 2 instead, runner `fbx-workbench-dl380-2`
(labels `self-hosted`, `Linux`, `X64`, `dl380`), so m93p-3 can be switched off. Its setup is in
`~/claude/fbx-next/dl380-usb/RUNNERS.md`.

## 0. Update 2026-12-26: hosted runners

The repo is public, so GitHub-hosted runners are free. `docs` and `lint-audit` now run on
`ubuntu-24.04`; `check/ci_jobs.py` requires that label and refuses the fleet. Sections 1 and 2 below
are the history of the fleet set-up; the tools, pins and hash checks in section 2 are unchanged.

## 1. Where the jobs run

- `docs` and `lint-audit` run on `[self-hosted, dl380]`. The runner is
  `fbx-workbench-dl380-2` on DL380 server 2 (labels `self-hosted`, `Linux`, `X64`, `dl380`),
  registered for this repo alone, as a systemd service of its own.
- The repo keeps its tools under `~/.cache/fbx-workbench-ci` (uv, Python, the virtual
  environment's downloads) and, for `lint-audit`, its own Cargo and rustup homes there, so it
  shares no tool with another repo's runs on the same user.
- No step uses a `setup-*` or cache action; every action is pinned to a full commit SHA and every
  image to a digest. `check/ci_jobs.py` holds these rules for every workflow file and every local
  action, wherever it sits: a `./` reference is resolved to its `action.yml` and checked, and one
  with no such file is refused (fbx-custody's copy of fbx-exchange's check, extended); its
  self-test refuses 27 planted breaches.
- Both jobs run Python from `check/ci_tools.sh`'s environment, never the box's own. The audit's
  Cargo target is under `RUNNER_TEMP`, which the runner empties at the start of each job, and the
  step removes it again before it is used, so the audit always builds from scratch.

## 2. The tools

`check/ci_tools.sh` provisions what `setup-python` and `pip install` did, and fails hard on a
mismatch or a failed download: uv from its release tarball, checked against a pinned SHA-256;
Python 3.14.9 through uv (uv 0.13.5 has no 3.14.10 build, which `setup-python` gave); and a
virtual environment with cogapp 3.6.0, markdown-it-py 4.0.0, mdurl 0.1.2 and PyYAML 6.0.3 from
`check/ci-requirements.txt`, installed with `--require-hashes` (fbx-exchange's file, the same
repo-doc tools). `lint-audit` gets Rust 1.96.0, the old repo's own pin, from
`dtolnay/rust-toolchain`.

## 3. A cancelled run

`docs` starts Structurizr with `docker run --rm`; a container left by a cancelled run ends on its
own when its command does, and is removed then. Nothing else is left behind, so there is no
cleanup step.

## 4. What it trusts

A pull request's code runs on the box as the runner's user, which can use Docker and is as good
as root there; `lint-audit` also brings the old repo's read token onto the box for its run. The
repo is private and only its collaborators open pull requests, which is trust a collaborator
already has. So, as in fbx-exchange's spec 1f, the tools a run keeps on the box (the managed
Python under `~/.cache/fbx-workbench-ci/python`, uv's package cache, the rustup toolchain) are
trusted: each run checks uv's tarball again and installs the packages with their hashes into a
fresh environment, but does not rehash the Python interpreter or the toolchain. A runner user of
its own, or a fresh runner per job, would close this. The same user runs the custody drill's
testnet4 node on that box (test coins only).

## Build or buy

- **GitHub's self-hosted runner** (actions/runner 2.338.2): used, as for fbx-exchange and
  fbx-custody.
- **fbx-custody's `ci_jobs.py` and self-test, fbx-exchange's `ci-requirements.txt`**: copied with
  this repo's label; `ci_tools.sh` is cut down from fbx-custody's (no Cargo target here). A shared
  copy in fbx-common would now serve three repos; that is the next step for these files.

## Done when

1. `python3 check/ci_jobs.py` passes on this repo's two workflows and `python3
   check/ci_jobs_selftest.py` refuses its 27 planted breaches; the check failed on the hosted
   workflows before this change.
2. This pull request's `docs` job runs on `fbx-workbench-m93p-3` and passes `python3
   check/repodocs.py check`.

## Verify

| Claim | Command | Pass |
|---|---|---|
| Item 1 | `python3 check/ci_jobs.py && python3 check/ci_jobs_selftest.py` (needs PyYAML) | two `PASS` lines, exit 0 |
| Item 2 | `gh run view <run> --json jobs -q '.jobs[].name'`, then the job's runner in `gh api repos/rahulgurjar1983/fbx-workbench/actions/runs/<run>/jobs` | `fbx-workbench-m93p-3`, conclusion `success` |
