# Proposal: restart FBatchEx in fresh repos

Status: approved by Rahul 2026-11-04 ("I approve spec and proposal"), after his review of 2026-11-03 and Codex review 4.
The same day, after Rahul asked to keep fbx-exchange to the product, the `fbx-workbench` row and
the rule on where plans live were added; those are for his approval.

## Why

FBatchEx ran for 4 months (2026-06-27 to 2026-11-03) as an unattended Ralph loop. It merged 960 PRs.
About 20% of the lines it changed went into product code; the rest went into the loop, gates,
heals, watchers and evidence files. Nothing was packaged for an outsider. All loops are now
stopped.

## Decisions taken (Rahul, 2026-11-03)

- First demo is for market makers and retail traders.
- Crypto first.
- Several repos under the GitHub owner `rahulgurjar1983`.
- Human-guided specs. Every proposal and spec gets an adversarial review by Codex before it
  reaches Rahul, and Rahul approves it before any code is written.

## Who owns what

- **Rahul** owns decisions: he approves each spec and merges PRs. He also tests each demo
  himself, in every role it serves, with a tester kit the spec provides (Rahul, 2026-11-04).
- **Claude** owns delivery: it builds, keeps the milestones, and reports a slip the day it
  shows.
- **Codex** is the adversary: it reviews every spec and every PR, trying to break them.

## Build for production, always

Rahul, 2026-11-03: "build towards prod always, and what is required of prod by all
participants." So:

- No paper-only code. Every spec ships code that production keeps. Until there is a licence,
  it runs in a certification environment with test assets.
- Real money needs specs 2 to 5 (identity checks, custody, resilience, licence), counsel's
  sign-off and a licence. It is not a configuration switch.
- `fbx-exchange/specs/prod-requirements.md` lists what production needs for retail traders, market makers,
  custodians, us, and regulators, with the rule behind each item. Each spec says which rows it
  closes.
- Records follow the strictest of the rules checked (7 years, write-once, microsecond UTC).
  Retention and export are settings. The aim is that counsel's answer on jurisdiction mostly
  changes settings, but counsel may still require design changes.

## Engineering standard

The old repo grew to 263,073 lines of Rust, 42% of it loop machinery, and was never measured
against an outside standard. Microsoft's lint set finds 4,630 issues in it, including real
defects in money code (`plans/rust-guidelines-audit.md`). Lints alone would not have stopped the
growth; the ban on unattended loops (below) does that. From the first commit of each new repo:

- Follow the [Microsoft Pragmatic Rust Guidelines](https://microsoft.github.io/rust-guidelines/).
  Put its M-STATIC-VERIFICATION lint set in the workspace `Cargo.toml` and fail CI on any
  warning. CI also runs rustfmt, cargo-audit, cargo-udeps and cargo-hack. `unsafe` is forbidden.
- Edition 2024; mimalloc in binaries.
- Errors are structs per crate (M-ERRORS-CANONICAL-STRUCTS); binaries may use anyhow.
- Logs go through `tracing` with message templates and `component.operation.state` event names.
- Money and ids are newtypes with checked arithmetic and no `as` casts.
- Each spec has a size target for non-test Rust (spec 1: 15,000 lines, counted by `tokei`). At
  each milestone, Rahul sees total repo growth by language next to what was delivered.
- Tests check outside ground truth where it exists, such as the exchange rulebooks we copy.

## How we work from now on

Keep:
- A short spec before code, with one measurable outcome.
- Feature branches, draft PRs, no pushes to main.
- Red-first tests for bug fixes.
- A deterministic, replayable core.

Stop:
- Any unattended loop that writes or merges code.
- Machinery that builds machinery: heals, scouts, nightly research, gates about gates.
- Gates on everything: no reading-level gate, no PR-mix gate, no evidence files in git.
- CI or envs on home boxes.

Start:
- Each spec names its demo, the seats Rahul tests it in, and its dated milestones.
- A slip of more than 3 days on a milestone means cutting scope, not adding process.
- One hosted CI workflow per repo, under 15 minutes.
- A weekly show-and-tell of something a non-engineer can click.
- A new tool, gate or service is added only when a spec's demo needs it.

## Repos: two product repos and a workbench

| Repo | Holds | Why separate |
| --- | --- | --- |
| `fbx-exchange` | Rust engine, REST API, records, the web page, and the AWS deploy (CloudFront in front of one EC2 instance, RDS, two S3 buckets in two regions) | one deployable stack, so spec 1 needs no cross-repo contract |
| `fbx-ccxt` | the Python ccxt package and the sample bot | makers install it on their own machines with `pip` |
| `fbx-workbench` | plans, schedules, the tester kit, its cards and its harnesses (except K6, ccxt's own tests, which is `fbx-ccxt` CI) | scaffolding, not product (Rahul, 2026-11-04: "keep the repo clean and focused"); never deployed to production |

More product repos come only when there is a second deployable thing. The AWS resources are one short
Terraform file in `fbx-exchange`, written fresh; nothing is ported from the old Terraform or
Ansible.

Product specs live in the product repo they change; one that spans both lives in
`fbx-exchange/specs/`. A product spec says what the product does and how it is tested in CI.
Schedules, milestones, testing sessions and other plans live in `fbx-workbench`.

The old `fbatchex` repo is read-only, a parts bin. Code leaves it only through a reviewed PR in
a new repo, and only the parts a spec names.

## Order of work

1. Rahul approves this proposal and spec 1.
2. Create the two repos, each with one CI workflow and branch protection.
3. Build spec 1 to its milestones, in small PRs, each reviewed by Codex and Rahul.
4. Rahul tests the demo in four seats with the tester kit (`tester/kit.md`) and writes notes.
   His notes decide spec 2. Before real money, outside makers and retail traders test it too
   (`plans/spec-1-delivery.md`, spec 5).
