# fbx-workbench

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

## Verify

Each harness adds its row here when it lands.

| What | Command | Expected |
| --- | --- | --- |
| Rust audit numbers | `gh workflow run lint-audit -R rahulgurjar1983/fbx-workbench --ref main`, then `gh run watch <run id> -R rahulgurjar1983/fbx-workbench --exit-status` | exit 0; the run summary contains `unique (lint, file, line, column) findings: 4630`; artifact `lint-audit` holds `clippy-diagnostics.json.gz` and `counts.txt` |

The job reads the private `fbatchex` repo, so it needs a read token first. Make a fine-grained
token on github.com (Settings, Developer settings, Fine-grained tokens): owner
`rahulgurjar1983`, only the `fbatchex` repo, Contents read-only, 7 days' expiry. Store it with
`gh secret set FBATCHEX_READ_TOKEN -R rahulgurjar1983/fbx-workbench --env old-repo-read`. The
`old-repo-read` environment takes runs from protected branches only, which here means `main`.
After the run, remove it with
`gh secret delete FBATCHEX_READ_TOKEN -R rahulgurjar1983/fbx-workbench --env old-repo-read`.
