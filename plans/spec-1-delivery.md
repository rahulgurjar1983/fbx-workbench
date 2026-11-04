# Spec 1: delivery plan

How spec 1 (`fbx-exchange/specs/001-crypto-batch-demo.md`) gets built and accepted. The spec
says what the product does and how CI tests it; this file holds the schedule and the
acceptance by people. Both were approved by Rahul on 2026-11-04 and moved here from the spec
the same day (Rahul: "keep the repo clean and focused").

## Accepted when

1. Every item of spec 1's Done when list holds.
2. **Rahul tests in four seats** (Rahul, 2026-11-04: "I'm going to be the testers"): two
   retail traders, a market maker and an auditor, each worked clean with the tester kit
   (`tester/kit.md`). Accepted when the kit's own Done when list holds, as that file stands
   after any agreed cuts.

**Before real money** (spec 5): outside makers and retail traders, not involved in building
it, test in certification. Spec 1 is tested by Rahul alone, who knows the design; strangers
find what he cannot. Rahul decided against an outside session before the order of specs 2 to
5 is set (2026-11-04).

## Milestones (a hypothesis; re-estimated after milestone 1)

1. **2026-11-14:** the matching core passes every clearing and property test. Time taken is
   measured, and milestones 2 to 4 are re-estimated from it.
2. **2026-11-28:** journal, write-once records, snapshots and restore; API and accounts run
   locally; PR CI green and timed.
3. **2026-12-05:** web page and ccxt bot trade together; certification environment live.
4. **2026-12-18:** Rahul's four seat sessions (week of 2026-12-14) and notes written.

The tester kit adds milestones 1b (2026-11-21, task cards for Rahul to approve) and 3b
(2026-12-11, the kit's harnesses pass); see `tester/kit.md`.

At each milestone Rahul sees the non-test Rust line count against spec 1's 15,000-line target,
and repo growth by language next to what was delivered.

If a milestone slips by more than 3 days, Rahul and Claude cut scope and edit spec 1's Done
list in the same change. Cut first: `editOrder`, IP allowlists on keys, then the curves chart
on the page (the API still publishes the curves). The records rules are never cut.

## What comes from the old repo

The clearing and allocation code (old `fbx-auction`) and the ccxt class (old
`connectors/ccxt`), each ported in reviewed PRs, cut to this scope, and fixed for the defects
in `plans/rust-guidelines-audit.md`. Nothing else is ported.
