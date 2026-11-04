# Old fbatchex Rust vs the Microsoft Pragmatic Rust Guidelines

Date: 2026-11-03. Tree: `fbatchex` commit 4e8756c616682198d0f20e0d8d4a3dde7441a485 (`origin/main`),
exported with `git archive` into a scratch copy. Guidelines:
https://microsoft.github.io/rust-guidelines/guidelines/checklist/index.html

Scope: this checks the rules that a tool or a count can measure. It is not a full review
against every guideline. Lint findings include style and documentation advice as well as real
defects; the defects found are listed separately below.

## How big it got

| Where | Rust lines |
| --- | ---: |
| Test files (`crates/*/tests/`) | 146,607 |
| Crate source (`crates/*/src/`, includes inline tests) | 93,464 |
| `crates/*/examples/` (mostly proof "drive" programs) | 22,851 |
| Other | 151 |
| **Total** | **263,073** |

`fbx-health`, which is loop machinery and not exchange code, has 110,723 of those lines
(33,192 source + 77,531 tests), or 42%. The clearing code (`fbx-auction`) has 4,823 source
lines. The repo also has 45,513 lines of shell and 25,147 of Python, nearly all machinery.

## How to reproduce

1. `git archive 4e8756c61 | tar -x -C <dir>`.
2. Apply `audit/cargo-toml.patch`. It adds the exact `[lints.rust]` and `[lints.clippy]` set from
   M-STATIC-VERIFICATION to the workspace, and turns the repo's three `deny` lints into `warn`
   so the run completes.
3. `cargo clippy --workspace --all-targets --message-format=json` with Rust 1.96.0 and
   `audit/Cargo.lock`. The raw output is `audit/clippy-diagnostics.json.gz`.
4. `python3 audit/count.py <dir> audit/clippy-diagnostics.json.gz` prints every number below.
   A finding is one unique (lint, file, line, column).
5. Line counts: `find . -name '*.rs' -not -path './artifacts/*' -print0 | xargs -0 wc -l`,
   split by path.

## Scorecard

| Guideline | Result | Evidence |
| --- | --- | --- |
| M-STATIC-VERIFICATION | **Fail** | The recommended lint set was never on. Turning it on gives 4,630 findings. 3,970 are outside `tests/` folders, though that count still includes inline test modules. cargo-audit ran in CI; cargo-udeps and cargo-hack did not. |
| M-UNSAFE | Pass | `unsafe_code = "deny"` in the workspace; all 22 crates inherit it (`[lints] workspace = true`); no `unsafe` in source. |
| M-STRONG-TYPES | Partial | `Price` and `Quantity` newtypes exist, but there are 285 cast warnings: 127 may wrap, 125 may truncate and 33 lose the sign. |
| M-PANIC-ON-BUG / M-PANIC-MESSAGE | Unclear | 86 `unwrap()` and 264 `expect()` in non-test source. Some may be correct panics on bugs; 141 public functions can panic without saying so in their docs. |
| M-ERRORS-CANONICAL-STRUCTS | **Fail** | 51 public error enums, 1 public error struct, and 185 functions returning `Result<_, String>`. |
| M-FROM-ERROR | Partial | 67 `map_err(\|_\| …)` calls throw away the cause. |
| M-LOG-STRUCTURED / M-LOG-NOT-PRINT | **Fail** | 25 `tracing` calls in 80,287 lines of non-test source, and 66 `println!`, `eprintln!` or `dbg!`. |
| M-MIMALLOC-APPS | **Fail** | No crate uses mimalloc. |
| M-LATEST-EDITION | **Fail** | Edition 2021; the latest is 2024. |
| M-BALANCED-MODULES / M-SMALLER-CRATES | **Fail** | `fbx-rest/src/gateway.rs` is 4,356 lines; `fbx-health` has 28,678 non-test source lines. |
| M-MODULE-DOCS | Mostly | 256 of 276 source files open with `//!` module docs. |
| M-CANONICAL-DOCS | Partial | 1,699 of 2,013 public functions are documented; 332 lack an `# Errors` section and 677 doc summaries are too long. |
| M-CRATES-FLAT-FOLDER / M-CARGO-WORKSPACE | Pass | One `crates/` folder; lints, edition and MSRV come from the workspace. |

## Real defects found in money and engine code (examples)

- `fbx-risk/src/variation.rs:127`: `amount as i128` from `u128`, which can wrap.
- `fbx-risk/src/collateral.rs:43`: `ticks() as u128` from `i64`, which loses the sign, so a
  negative tick count becomes a huge number.
- `fbx-journal/src/event.rs:362`: `Vec::with_capacity(n_fills as usize)` with `n_fills` read
  from the journal, so a corrupt record can ask for a huge allocation.

## Why it happened

The loop graded itself on gates it wrote, such as readability, PR mix and evidence files. None
of those gates measured the Rust against an outside standard. A lint gate alone would not have
stopped the growth, though. The machinery was the larger failure, and the proposal deals with
it directly: it bans unattended loops, and Rahul reviews repo growth against delivered
features at each milestone.
