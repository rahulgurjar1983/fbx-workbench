# Notes: <seat>, <date>

`fbx-cert report` (K1) fills in the session and the request log. Rahul fills in the rest.
Clean tasks and guided experiments are kept in separate tables: only clean tasks tell us
where a stranger would get stuck.

## Session

- **Seat:** <Retail A | Retail B | Market maker | Auditor>
- **From, to (UTC):** <start> to <end>
- **Clean setup:** <new browser profile or virtualenv; docs used>
- **`fbx-verify watch` coverage:** <share of the session's seconds>; gaps: <list>
- **Session report:** <path written by `fbx-cert report`>

## Clean tasks

Done or not: yes, part or no. Ease from 1 to 7: 1 is very hard, 7 is very easy.

| Card | Done or not | Minutes | Ease from 1 to 7 | Where stuck | Insider knowledge used | Objections | Needed before real money |
| --- | --- | --- | --- | --- | --- | --- | --- |
| <id> | | | | | | | |

## Guided experiments

| Card | Done or not | Minutes | Ease from 1 to 7 | Where stuck | Insider knowledge used | Objections | Needed before real money |
| --- | --- | --- | --- | --- | --- | --- | --- |
| <id> | | | | | | | |

## Scenario runs

| Card | Scenario | Run id | Result: pass, fail or inconclusive | Tries |
| --- | --- | --- | --- | --- |
| <id> | | | | |

## Checks

- **`fbx-verify check`:** <pass or the failures; its "cannot check" list>
- **`fbx-audit`:** <auditor seat only: pass or the first bad record>

## Before real money

- **What would stop me trading real money here:**
- **Problems, worst first:**
- **What this says about the order of specs 2 to 5:**
