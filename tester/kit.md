# The tester kit for spec 1

Status: approved by Rahul 2026-11-04, after Codex reviews 55 to 60. The seat list, K3's "not in the
kit" list and the K1 columns were revised with the task cards (milestone 1b), for Rahul to approve
with them.
On 2026-11-04 the kit moved out of the product repos into this one (Rahul: "keep the
repo clean and focused"). All harnesses live here except K6, which is product CI and lives in
`fbx-ccxt`. Where each harness lives, and K7 leaving spec 1's size count, were decided in that
move and are for Rahul's approval. Spec 1 is `fbx-exchange/specs/001-crypto-batch-demo.md`; its
rules and Done when items are cited from there.

## Why

Rahul, 2026-11-04: "I'm going to be the testers, give me harnesses that are worthy of the
role in testing as" (the message ends there). So no outsiders are named or booked for spec 1.
Rahul tests the demo himself, in every role spec 1 serves, and this kit gives each role the
tools it needs to test properly. It replaced the outsider sessions that spec 1 first planned;
the acceptance it serves is in `plans/spec-1-delivery.md`.

## What a lone tester misses, what the kit does about it, and what stays a gap

| An outsider brings | The kit's mitigation | What stays a gap |
| --- | --- | --- |
| Fresh eyes: where a stranger gets stuck | clean seats, public docs only, and an "insider knowledge used" column in the notes | Rahul cannot forget the design; the notes can only mark where he used it |
| Other people to trade against | the crowd: seeded bots trading through the public API (K2) | bots are not real traders: no real strategy, risk limits or reluctance to trade |
| Their own code and their own doubts | ccxt's own test suite (K6), Rahul's own ccxt code, and checks that do not rely on our code where that is possible (K4, K7) | his code and doubts are still one person's |
| Luck: hitting a rare case | the switchboard makes rare cases happen on cue (K3) | cases nobody thought of are not on it |

The gaps are real. `plans/spec-1-delivery.md` records that outside makers and retail traders
test in certification before real money (spec 5). Rahul decided against an outside session
before the order of specs 2 to 5 is set (2026-11-04).

## Rules every harness follows

- It runs against the real certification environment or the real local stack, never a mock
  of the exchange.
- **Every result is pass, fail or inconclusive.** Inconclusive means the setup did not
  happen (for example, a crowd order missed its seal), and the result names what was missing.
  An inconclusive run is repeated, up to three times; after that it is reported as it is. It
  is never counted as a pass.
- It fails hard if a tool, a credential or a check cannot run.
- **What is seeded and what is not.** Each bot's decisions are a pure function of a seed and
  its logged inputs, and are replayed offline to give the same orders. Arrival order at the
  exchange, live Coinbase prices, AWS timing and a crash's moment are not reproducible. They
  are recorded, and every pass or fail is decided from the records, not from what a bot saw.
- **Safety:** before acting, a harness checks the API host, the AWS account id and every
  target resource id against an allowlist written by the certification Terraform. Production
  is never on that list.
- Each harness has a verify command with an expected result in this repo's README Verify
  table.
- Where an existing tool fits, the harness uses it and says which; where none fits, it says
  why.

## The seats

Rahul tests in four seats, each with its own task cards. Each trading seat (both retail
seats and the maker) has its own certification account, email address and second factor,
and claims test funds from the faucet first; the crowd runs at `normal` throughout its
session. The auditor seat has no trading account: it has the read-only role of K7. A **task card** gives a goal and how he knows he reached it, not the
steps. He works a seat **clean**: a new browser profile or virtualenv, and only the public
docs (the page's help and the `fbx-ccxt` README). He does not read the spec, the code or this
kit while in a seat.

Cards are of two kinds, and the notes keep them apart. **Clean tasks** (no mark) test whether
a stranger could do it from the docs. **Guided experiments** (marked *guided*) follow a
switchboard scenario's printed steps; they test the market's behaviour, not the docs, so they
give no evidence on where a stranger gets stuck. In each seat he works every clean card
before any guided one, so a scenario's printed steps cannot teach him a clean card's answer.
Each card has a time box, and a seat's boxes add up to at most three hours. Every mandatory
scenario (Done when 4) has a guided card.

1. **Retail A, first time.** The web page only.
    - A1. Sign up with a second factor and claim test funds.
    - A2. Buy 0.01 BTC paying no more than a price you choose. Find the price you paid, the
      batch's volume and its curves, and say whether the page's explanation of how the price
      was set makes sense to you.
    - A3. Place an order and cancel it before the seal. Place one a second before a seal and
      find which batch it joined.
    - A4. Find your full order history and the public trade report for one of your fills.
    - A5. Sign out of every session from one place.
    - A6. *Guided:* the carry-over scenario. See that an order resting from an earlier batch
      fills before a newer order at the same price (rules 7 and 8).
2. **Retail B, trying to break it.** The web page and the raw API with `curl`.
    - B1. Each of these must be refused with its published error: a 201st open order; a 21st
      request in one second; an order above 1,000 BTC; a buy priced more than 10% above the
      reference; a sell priced more than 10% below it; an order your balance cannot cover;
      and an order that crosses your own resting order (the later one is refused, rule 6).
    - B2. Repeat a client order id: one order is placed (rule 2).
    - B3. Try to see another account's open orders, or anything about the open batch.
    - B4. *Guided:* during the records-outage scenario, find what the page and the API tell
      you.
    - B5. *Guided:* the seal-edge scenario. Orders and cancels sent in the second before and
      after a seal: see which batch each joined, and that a cancel taken before the seal
      kept its order out of that batch (rule 4).
    - B6. *Guided:* the cliff scenario. Try to move a batch's price with one resting lot
      (rule 9 step 2).
3. **Market maker.** `pip install fbx-ccxt` in a new virtualenv, then his own code.
    - M1. Run the sample bot of under 50 lines.
    - M2. Run ccxt code he wrote himself, changing only the exchange id and keys.
    - M3. Use the kill switch (`cancelAllOrders`) in the middle of a batch. Kill the bot,
      restart it, and rebuild its open orders and fills from the API using reply watermarks
      (rule 15).
    - M4. *Guided:* run the snipe scenario, then quote both sides for 45 minutes with the
      crowd's sniper on, and read the scorecard (K5) once 30 more batches have passed, so
      every markout horizon has data.
    - M5. *Guided:* run the tie scenario for three batches. From the seat, see your own
      rotation number and that you win the tied lot in some batches and not others. The
      scenario's check shows both accounts' numbers (rule 11 shows each account only its
      own).
4. **Auditor.** The auditor's read-only role and `fbx-audit` (K7).
    - R1. Export one day. Check that every RTS 2025/416 field is filled or marked not
      applicable.
    - R2. Run `fbx-audit` over that day and read its report.
    - R3. Take one of Retail A's fills and trace it from the order to the outcome, the trade
      report and the archived segment.
    - R4. *Guided:* after the records-outage and backup-block runs, find the incident
      records and the late trade reports, and check each is classified as rule 13 requires.

The cards live in `tester/cards/`, one file per seat, with the notes template in
`tester/notes-template.md`. A card whose result needs an answer the seat must find for
itself, such as B1's list of limits, is scored from an answer key in `tester/answers/`,
which Rahul opens only after the seat's last clean card. Rahul approves them at milestone 1b.
`python3 check/cards.py` checks their form, not their wording: it fails if the card files and
this list differ in any card id or kind, if a card lacks a goal, a "done when" list or a time
box, if a clean card contains a scenario command, if a seat's time boxes add up to more than
three hours, if a mandatory scenario has no guided card, or if the template lacks a K1
column.

## The harnesses

### K1. Notes and session report

- **For:** every seat.
- **What it does:** `fbx-cert report --seat <seat> --from --to` writes
  `notes/<date>-<seat>.md`. It joins the API access log and the journal by request id: each
  request the server logged for the seat's sessions and keys, whether it was accepted or
  refused and why, the journal record it
  made if any, each batch the seat took part in and its outcome, and each switchboard run in
  the window. Requests refused before reaching the writer, such as in a records outage, come
  from the access log alone and are marked so. Next to each card it leaves columns for
  Rahul: done or not, minutes, ease from 1 to 7, where stuck, **insider knowledge used**,
  objections, and needed before real money. Ease is the Single Ease Question, a standard
  one-question rating asked after each usability task.
- **Limit:** it shows what the server logged, not what the seat sent. A request lost before
  the server never appears; gaps in the access log's own sequence are flagged.
- **Built on:** the access log and the journal export (spec 1 Records 1 and 9).
- **Verify:** a scripted seat session against the local stack sends a known list of
  requests, including refused ones; the report lists each one exactly once.

### K2. The crowd

- **For:** every trading seat. Without it, Rahul trades against nobody.
- **What it does:** bots that trade through `fbx-ccxt`, the client a maker installs, on
  accounts labelled "certification liquidity" (rule 14):
    - **makers** quoting a ladder around the Coinbase mid, refreshed each batch;
    - **noise traders** placing small orders at random, like retail flow;
    - **value and momentum traders** leaning on a private fair value or on recent prices;
    - **a sniper** that watches Coinbase and, when the mid moves more than a set number of
      ticks since the last seal, sends orders that hit quotes left stale by the move.
- **Presets:** `quiet` and `normal` (most batches trade) run the bots. `busy` runs spec 1's
  Done when 9 generator instead, on its own 200 certification liquidity accounts: on average
  each sends 7.5 requests a second and holds 50 open orders, inside the limits of 20 and 200.
  `fbx-crowd hold` stops every bot from sending for named batches, which the switchboard uses.
- **Built on:** the agent kinds of ABIDES (J.P. Morgan's open source market simulator):
  noise, value, momentum and market makers. ABIDES itself is not used: it runs its own
  simulated exchange in one process and cannot trade through a remote API. The bots borrow
  the kinds, not ABIDES's tuning, so they make no claim to behave like a real market.
- **Lives in:** this repo, `crowd/`. It installs `fbx-ccxt` like any maker.
- **Verify:** (a) each bot's decisions, replayed offline from a seed and logged inputs (a
  recorded Coinbase tape and book), give the same orders twice; the sniper fires on a tape
  with a known move and not on a flat one. (b) Against the local stack, `normal` for 10
  minutes gives a trade in at least 9 batches out of 10.

### K3. The switchboard

- **For:** every seat. It makes rare cases happen on cue.
- **What it does:** `fbx-cert scenario list`, `run <name>` and `check <run id>`. Each
  scenario prints what Rahul should do and see, checks its preconditions, runs, and its check
  reads the records to give pass, fail or inconclusive.
- **Market scenarios.** For the scenario's batch, `fbx-crowd hold` stops the other bots and
  the crowd places only the planned orders; the printed steps tell Rahul's seat exactly what
  to place. The check rebuilds the sealed book from the records. If it is not the planned
  book (a missed order, another seat's order), the result is inconclusive. Otherwise the
  outcome must equal the Python rules' result on that book, and the expected result below.
  Each book was run through fbx-exchange's `check/clearing_cases.py` on 2026-11-04; prices are in ticks
  from the reference R, and sizes in lots. N is the scenario's batch.
    - **carry-over:** seat buy 5 at R, resting from batch N−1; crowd buy 5 at R and crowd sell
      3 at R, both new. Expected: price R, volume 3, the seat's buy fills 3, the crowd buy 0
      (rule 8).
    - **snipe:** seat sell 2 at R+1 and seat buy 2 at R−1, resting; sniper buy 2 at R+3, new.
      Expected: price R+3, volume 2, the seat's sell fills 2 at R+3, keeping 2 ticks a lot
      (rule 9 step 2).
    - **cliff:** crowd buy 5 at R+1 and seat sell 5 at R−1, new; then the same plus a seat
      sell 1 at R−2 resting. Expected: price R without the resting lot, R+1 with it.
    - **tie:** in each of three batches, the seat and a crowd maker each send an IOC sell 1
      at R and a crowd taker sends a buy 1 at R. Expected: one tied lot each batch, to the
      account with the lower rotation number (then lower account id), whose number becomes
      that batch. With equal starting numbers the winner alternates.
    - **seal edge:** orders and cancels from the seat in the second before and after a seal:
      each lands in the batch its acceptance record names, and an order cancelled before
      the seal is not in that seal's sealed state.
- **Fault scenarios.** Real faults in the certification AWS account. Each runs as an AWS
  Fault Injection Service (FIS) experiment, so FIS's time limit and its CloudWatch stop
  condition apply. Faults that need a command on the host use FIS's own
  `aws:ssm:send-command` or `aws:ssm:start-automation-execution` actions. Before each fault,
  the switchboard checks the target's `env=certification` tag and the account id from AWS STS,
  as well as the allowlist. Each fault has an undo on its own timer: an EventBridge Scheduler
  one-time job, set before the fault starts, that runs the undo through AWS's control plane
  (bucket policy, security group), so neither a crashed switchboard nor the fault itself can
  stop it. The clock undo runs on the host through SSM, which a 2-second step does not
  break. A health check follows each undo: the writer is sealing, the clock is trusted,
  replication is current.
    - **backup block (mandatory):** a deny for the replication role is added to the backup
      bucket's policy for 10 minutes, by an SSM Automation run. FIS's
      `aws:s3:bucket-pause-replication` is not used: AWS says objects may go on replicating
      for up to an hour after it starts. Expect: trading goes on, replication fails, the
      watcher pages, the backup position stops; after the undo, S3 Batch Replication copies
      the failed objects and the hourly check finds every primary object in the backup.
    - **records outage (mandatory):** FIS `aws:network:disrupt-connectivity` with the S3
      scope on the writer's subnet for 60 seconds, started 2 seconds before a seal whose
      batch holds crowd orders that cross. Set-up checks, each run: the writer's S3 uploads
      failed during the fault (its upload error count rose), and the seal record and the
      outcome record of that batch are in the database but not in the bucket. If either is
      missing, the run is inconclusive. Expect, from recorded times: the first "records
      unavailable" refusal comes when the oldest unarchived record is between 5 and 6
      seconds old; the outage page; seals skipped; the 30-second unconfirmed-batch alarm
      (rule 13); then the batch's reports published once and recorded late; and trading
      again at the first scheduled seal after the backlog is archived.
    - **no reference:** rule 3 uses the last clearing price for 10 minutes, so the crowd
      holds until the last clear is more than 10 minutes old (checked from public data), then
      the writer's security group is swapped by an SSM Automation run for one with no
      internet egress (S3, RDS and SSM stay reachable through VPC endpoints) for 3 minutes.
      Expect: once the last Coinbase price is over 10 seconds old, new orders are refused
      with "no reference price" and seals end in holds. About 15 minutes long.
    - **database failover:** FIS `aws:rds:reboot-db-instances` with `forceFailover`.
      Expect: no acknowledged record lost and no fill twice, checked by K7 over the window.
    - **writer crash:** the writer is killed by `aws:ssm:send-command` at a random moment
      under the `busy` crowd; the moment is recorded. Expect: each fill exactly once, and the
      maker seat's bot reconciles from its watermarks.
    - **clock step:** `aws:ssm:send-command` steps the system clock 2 seconds. This tests
      the real clock monitor (Records 7): expect a clock fault (error above 1 ms or sync
      lost), new orders and modifies refused, cancels taken and seals skipped. The case of a
      batch sealed in the milliseconds before a fault cannot be timed from outside; Done when
      4 tests it with the clock as an input. If the monitor does not trip,
      that is a spec 1 failure, not an inconclusive run. The undo is `chronyc makestep`
      followed by a wait until chrony reports an error under 1 ms.
- **Not in the kit:** losing the primary region. Done when 3 tests it, and the weekly
  restore drill (Records 6) restores from the backup alone. Doing it in certification would
  end the sessions' continuity; it can be an operator drill later. A collar hold also cannot
  be made on cue without faking the reference, so it stays in the tests (Done when 3).
  Nor are queued changes to a sealed order (rule 4). An order is sealed only from the seal
  to its outcome record, normally a few milliseconds, with no minimum, so no request from
  outside, by hand or by script, can be timed into that window reliably, and the same build
  in certification has no switch to widen it. Spec 1's Rust tests cover queued cancels and
  modifies, including "order changed by fill", with time as an input (Done when 1 to 3).
  The original card B2 asked for both by hand; it was dropped from the cards for this
  reason.
- **Lives in:** this repo: `fbx-cert/`, and the FIS templates and SSM documents in
  `terraform/`, which reads the certification stack's outputs for the allowlist.
- **Verify:** each built scenario runs once in certification before the sessions and its
  check passes. Each check also has tests on altered copies of those records: at least one
  alteration that must fail (for example, the tied lot given to the higher number, or a
  report published before its outcome was archived), and one with the set-up missing that
  must be inconclusive.

### K4. Second opinion

- **For:** retail seats and the maker. What a doubtful participant can check without trusting
  our code, and a clear list of what they cannot.
- **What it does:** two commands, using only the public API and the seat's own key.
    - **`fbx-verify watch`** runs on Rahul's own machine during every session. It polls every
      public endpoint each second and stores each response with its own receive time and the
      machine's clock offset from NTP, checked each minute. It also keeps the published
      chain hash each second (an anchor held outside our systems, Records 5) and records the
      Coinbase best bid and ask from Coinbase's public WebSocket ticker for the scorecard.
      Gaps in its own coverage are listed.
    - **`fbx-verify check`** then reads what `watch` stored, and the seat's own history.
- **Consistency checks** (they can catch our mistakes, but passing proves only consistency):
    - the published volume is the largest `min(D(p), S(p))` on the published curves, and at
      the batch price the curves give that volume. The price may lie between two limits (rule
      9 step 5 can pick the reference inside a range), so `D` and `S` are read as step
      functions there;
    - the batch's public trade reports add up to the published volume, all at the batch price,
      each with every RTS 2025/417 Annex II field;
    - each of the seat's own fills has a public trade report.
- **Checks from Rahul's own observation:**
    - **timing:** a report became visible between the last poll that lacked it and the first
      that had it, widened by the clock offset. If even the start of that window is more
      than 30 seconds after the execution time, the report was observed late; if the end is
      within 30 seconds, it was observed on time; otherwise it is "not proven either way".
      A report in a gap of `watch`'s coverage is "not observed". These are Rahul's own
      observations; whether a late report was recorded and classified as rule 13 requires is
      checked by the auditor (K7).
    - **no open-batch data:** across every poll, no price, volume or order of an open batch
      appeared. This is a search of what was polled, not a proof that nothing ever leaked.
- **The seat's own orders** (rules 8 and 10). The account's history gives each order's state
  at each seal: an order counts in a batch only if it was live then (accepted, not cancelled,
  not yet filled, at the seal's journal position) and eligible at the batch price. Among
  those, on one side: if an order filled, every order of the seat with higher priority
  (better price; or the same price and an earlier priority batch; or the same price and
  batch and a lower sequence number) must have filled in full. This follows from rule 10:
  groups fill in priority order, and an account's lots fill its own orders by sequence
  number. Every fill is at the batch price and within its limit, and no order fills more than
  its size. Every reply the seat kept has a watermark on the active chain. Spec 1 rule 15
  gains the fields this needs: an account's own orders show their priority batch and
  sequence number, and its order history lists every accept, modify, cancel, fill and expiry
  with its journal position, in journal order. `watch` stores the history it read, for K7.
  **Assumption:** the seat cannot prove that history is complete, because
  journal positions are shared by all accounts; K7 checks it against the journal.
- **What it cannot check, printed every run:** that the curves match the sealed book, which
  of the largest-volume prices rule 9 chose, other accounts' pro-rata shares and ties, and
  that no report is missing for other accounts' fills. Those need other accounts' orders,
  which are never public; the auditor seat checks them (K7).
- **Built on:** the Python rules in fbx-exchange's `check/clearing_cases.py`, written apart
  from the Rust core. This repo carries a copy, and its CI fails if the copy differs from the
  one in `fbx-exchange` at the pinned commit.
- **Lives in:** this repo, as the `fbx-verify` command. Living outside the product repos keeps
  it honest: it can use only what a participant has.
- **Verify:** passes on a recorded certification session. Fails, naming the fault, on copies
  with one fault each: a batch price where the curves give less than the published volume,
  a fill above its limit, a missing report for an own fill, a lower-priority own order filled
  before a higher one. A report first seen with its window wholly past 30 seconds is reported
  as "observed late", not as a fault: K4 cannot tell an exchange failure from an expected
  late report in a fault scenario. K7 decides that from the records.
  Passes on copies with valid cases that look like faults: a price between two limits (the
  rule 9 example clearing at R between R−1 and R+1), another largest-volume price than the
  one rule 9 would pick (reported as "not checked", not as a fault), an unfilled
  better-priced order cancelled before the seal, and one that was not eligible.

### K5. Maker scorecard

- **For:** the maker seat. Numbers to judge rule 9 step 2 and the sniping claim by.
- **What it does:** `fbx-verify maker --from --to` reports, from the seat's own fills and the
  Coinbase bid and ask tape `watch` recorded:
    - **markouts:** for each fill, the move of the Coinbase mid (best bid and ask, last tick
      at or before each time) from the seal to 1, 5 and 30 batches later, in ticks per lot,
      signed against the maker; a fill with no tick in the 5 seconds before a time shows "no
      data";
    - **improvement kept:** for resting fills, the ticks between the limit and the batch
      price;
    - **stale fills:** fills where the Coinbase mid at the seal was past the quote's limit;
    - fill ratio, resting versus new fills, and tied lots won.
- **What it is not:** a pass or fail on the exchange, or proof that makers are protected. It
  describes what happened in his sessions. It makes no comparison with a continuous order
  book, because the other traders would have acted differently there.
- **Built on:** markouts, the standard adverse-selection measure in transaction cost
  analysis; Coinbase's public WebSocket ticker.
- **Lives in:** this repo.
- **Verify:** on a fixed set of fills and a fixed tape, every number matches a table worked
  by hand in the test, including a "no data" case.

### K6. ccxt's own tests

- **For:** the maker seat. A maker's first move is to point their existing ccxt code at a new
  exchange.
- **What it does:** runs ccxt's own live public and private exchange tests against
  certification with the maker seat's key.
- **Built on:** ccxt's test runner, which refuses a pip-installed ccxt and runs from a ccxt
  source checkout. Checked on 2026-11-04 with ccxt 4.5.91: a sparse checkout of its `python/`
  folder (40 MB) loads an exchange class from outside ccxt once it is registered on
  `ccxt.async_support` under its id, so no fork is needed. The runner pins that ccxt tag.
  ccxt documents its private tests as not changing balances.
- **Coverage:** a manifest in `fbx-ccxt` maps each method `fbx-ccxt` offers (rule 15) to
  the ccxt tests that cover it, and lists the methods ccxt has no live test for; those are
  covered by `fbx-ccxt`'s own tests. The runner's list of tests run, skipped and failed must
  match the manifest, so a new skip or a missing test fails the run. The full live run is
  first possible at milestone 3, when certification is up; what was checked on 2026-11-04 is
  only that the runner loads the class.
- **Lives in:** `fbx-ccxt`, as part of its own CI: nightly against certification and on demand.
  Unlike the other harnesses, this is an automated test of a product, so it stays with the
  product.
- **Verify:** passes for every supported method; fails on a build whose `fetchMyTrades`
  returns a malformed trade.

### K7. The auditor's tool

- **For:** the auditor seat. What a regulator or outside auditor would run.
- **Inputs:** (a) a read-only IAM role on both buckets: read objects and their versions,
  read Object Lock retention and legal holds, list; (b) the day's export (Records 9) and the
  repo's field file; (c) what `watch` stored on Rahul's machine (K4): the public feed as he
  observed it, the chain hashes he kept, and each seat's order history as K4 read it. No
  database access. A check whose input does not cover a batch reports it as not checked.
- **What it does:** `fbx-audit --from --to` reads segments and snapshots straight from the
  bucket.
    - Every segment in the range is under Object Lock in compliance mode with the set
      retention, read from S3's own retention data.
    - The hash chain is unbroken from the first record of the active chain, and its hashes
      match the ones `watch` kept on Rahul's machine (K4) wherever those overlap. In
      certification the whole chain is replayed from its start; a later spec can start from
      an audited snapshot.
    - Each seal's commitment `C` is recomputed from the replayed book and matches the seal
      record.
    - Each batch is cleared again from its sealed state by `fbx-core` and by the Python
      rules, and both match the recorded outcome, rotation numbers included. **Limit:** the
      book is rebuilt by our own replay; the Python rules check the clearing independently,
      and `C` ties the rebuilt book to what was committed at the seal.
    - The curves `watch` observed equal those of the sealed book.
    - Every fill in the journal has exactly one trade report record with every Annex II
      field; for the batches `watch` covered, that report was also seen on the public feed.
    - Each report's timing class, and each "trade report late" record and incident record,
      is what rule 13 requires given the recorded times.
    - The account histories K4 used are complete against the journal.
    - The RTS 2025/416 field file is complete and filled in the export.
- **Not covered:** pages and alarms live in the alerting system, not the records. The
  auditor sees the incident records; the operator shows the pages.
- **Built on:** the replay of Done when 3 and the Python rules of K4.
- **Lives in:** this repo, `fbx-audit/` (Rust), using `fbx-core` from fbx-exchange at a pinned
  commit. It is not counted in spec 1's size.
- **Verify:** passes on a clean certification day. Fails, naming the first bad record, on a
  copy with one record changed, one segment missing, one outcome edited, one curve edited,
  one late report with no "trade report late" record, and one seat history with a fill
  removed.

## Done when (spec 1's delivery, `plans/spec-1-delivery.md`)

1. Each harness not cut (see below) passes its verify command, in CI where it can run there
   and in certification otherwise, with the result in this repo's README Verify table.
2. Rahul works all four seats clean, one session each, in the week of 2026-12-14.
3. On his sessions, every K4 and K7 check passes, or fails and is fixed and run again until
   it passes. Reports observed late, or marked "time uncertain", pass when K7 finds them
   recorded and classified as rule 13 requires. Apart from what K4 says it can never check
   (its printed list; K7 checks those), "not checked" is allowed only where `watch` had a
   gap, and `watch` covers at least 95% of each session's seconds; each gap is listed in the
   notes.
4. Every mandatory scenario passes. Mandatory: tie, carry-over, cliff, snipe, seal edge,
   records outage and backup block. A run still inconclusive after three tries does not
   count: its set-up is fixed and it is run again. The others are run if built; any he runs
   must pass.
5. `notes/` holds one file per seat with every column filled in. The notes set the order of
   specs 2 to 5.

## Estimate and milestones

| Part | Lines (not tests) | Build days | Needs first |
| --- | --- | --- | --- |
| K1 report | 250 Python | 1 | journal and access log (milestone 2) |
| K2 crowd | 700 Python | 3 | local API (milestone 2) |
| K3 switchboard | 500 Python, 300 Terraform and SSM documents | 5, plus 1 day of runs in certification | certification live (milestone 3) |
| K4 verify and watch | 700 Python | 3 | public API (milestone 3) |
| K5 scorecard | 300 Python | 1 | K4 watch |
| K6 ccxt runner | 100 Python | 1 | `fbx-ccxt` (milestone 3) |
| K7 audit | 700 Rust | 3 | replay (milestone 2) |

That is about 2,850 lines of Python and Terraform, capped at 3,500, and 700 lines of Rust, all
in this repo except K6's 100 lines in `fbx-ccxt`. Rahul sees the count by language at each milestone. Rahul's own time:
about an hour to approve the cards, and about three hours per seat session.

**The honest risk.** The kit is about 18 days of build work, Claude's, on top of spec 1's own
milestones 2 and 3, in the 27 working days from 2026-11-05 to 2026-12-11. The days above are a
guess, not a measurement. Milestone 1's real time (the delivery plan measures it) is the first evidence;
if it shows the plan does not fit, the cut list below applies, or the sessions move.

These slot into spec 1's milestones (`plans/spec-1-delivery.md`). Like those, they are
re-estimated after milestone 1.

- **2026-11-14 (1):** unchanged.
- **2026-11-21 (1b):** task cards and the notes template, for Rahul to approve.
- **2026-11-28 (2):** the crowd's offline replay tests pass; the crowd trades against the
  local stack; K7 runs on a local journal.
- **2026-12-05 (3):** the crowd runs in certification; the four seats exist; K4 passes on a
  certification session; the records-outage fault shown to break the writer's S3 calls.
- **2026-12-11 (3b):** K1, K3's mandatory scenarios, K5, K6 and K7 pass their verify
  commands.
- **2026-12-14 to 12-18 (4):** Rahul's four sessions; notes written by 12-18.

**If a milestone slips by more than 3 days,** Rahul and Claude cut scope and change the
cards and this Done list in the same commit. Cut first: the optional fault scenarios, then
K1 (Rahul writes notes by hand), then K5 (card M4 then ends at the snipe scenario's check).
The seats, the crowd, K4, K6, K7 and the mandatory scenarios are not cut.

## Decisions

- Four seats (two retail, one maker, one auditor): Rahul, 2026-11-04: "Yes". An operator seat,
  running the region-loss runbook, could come later.
- An early outside session before the order of specs 2 to 5 is set: Rahul, 2026-11-04: "No".
  Outsiders still test in certification before real money (spec 5).
