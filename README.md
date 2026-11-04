# fbx-workbench

Code that tests the fbx product repos (`fbx-exchange`, `fbx-ccxt`) from the outside: the tester
kit's harnesses, when they are built. Nothing here ships or runs in production. K6, ccxt's own
test suite, is product CI and lives in `fbx-ccxt`.

Plans, the tester kit, task cards and session notes are not kept in git. They live in the
Claude Doc "FBX Restart: Spec 1 and Proposal": https://claude.ai/artifact/KGaRgfDHtCKabYbUpBakoF.
This split is Claude's reading of Rahul's review of 2026-11-04 ("These repo is the wrong tool
for this job") and is for his approval.

- `audit/` holds the data behind the doc's Rust audit tab: the lint patch, the lock file, the
  raw clippy output and the script that counts it.

## Verify

Each harness adds its row here when it lands.

| What | Command | Expected |
| --- | --- | --- |
| Rust audit numbers | `git -C <fbatchex> archive 4e8756c61 \| tar -x -C <dir> && python3 audit/count.py <dir> audit/clippy-diagnostics.json.gz` | first line `unique (lint, file, line, column) findings: 4630`, exit 0 |
