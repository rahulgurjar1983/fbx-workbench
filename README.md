# fbx-workbench

Scaffolding around the fbx product repos (`fbx-exchange`, `fbx-ccxt`): plans, schedules, the
tester kit, its task cards and its harnesses. Nothing here ships or runs in production. One
harness is not here: K6, ccxt's own test suite, is product CI and lives in `fbx-ccxt`.

- `plans/` holds the proposal and spec 1's delivery plan (milestones, acceptance, cut order).
- `plans/rust-guidelines-audit.md` is the audit of the old repo against the Microsoft Rust
  guidelines, with its data in `plans/audit/`.
- `tester/` holds the tester kit (`kit.md`).

## Verify

Each harness adds its row here when it lands (tester kit, "Rules every harness follows").

| What | Command | Expected |
| --- | --- | --- |
