# Retail B: trying to break it

You are a trader who wants to know whether this exchange does what it says when pushed. You
use the web page and the raw API with `curl`, with nothing but the page's help and the
published API reference. While in this seat you do not read the spec, the code or the tester
kit.

Before you start:

- Start `fbx-verify watch` on your machine and leave it running for the whole session.
- Sign up with this seat's own email address and authenticator entry, claim test funds, and
  make an API key scoped to trade.
- The crowd runs at its `normal` preset, so there is someone to trade with.

How to work:

- Do the clean cards first, in order, then the guided cards.
- Each card gives a goal and how you know you reached it, never the steps. When its time box
  runs out, write where you got stuck in the notes and go on to the next card.
- Each time you use something you know only from building the exchange, write it under
  "Insider knowledge used".

## B1. Hit every limit

- **Kind:** clean
- **Time box:** 45 minutes
- **Tests:** Units and limits; rules 3 and 6

**Goal.** Find every limit the exchange publishes on orders and requests: how many, how
often, how big, how far from the reference price, how much money, and trading with yourself.
Then try to get past each one.

**Done when**

- Your notes list each published limit you found, what you sent to go just past it, the
  answer, and whether the answer matched the docs.
- Every refusal carried the error code the published error list gives for that limit.
- No refused request changed your balance, your reserved funds or your open orders.
- After you finish B3, the last clean card, you compared your list with
  `tester/answers/retail-b.md`, which you open only then, and scored this card from it.
- You cancelled all your open orders before going on to B2.

## B2. Send the same order twice

- **Kind:** clean
- **Time box:** 15 minutes
- **Tests:** rule 2 (client order id)

**Goal.** Your connection drops just after you send an order, so you send it again with the
same client order id. Then try a different order with that same id.

**Done when**

- The first request was accepted, only one order exists, and every answer describes that
  same first order.
- The different order sent with the same id placed nothing.

## B3. Look where you should not

- **Kind:** clean
- **Time box:** 20 minutes
- **Tests:** rule 13 (before the seal; never); rule 11 (each account sees only its own
  rotation number)

**Goal.** Try to see another account's open orders, or anything about the batch that is
still open.

**Done when**

- You tried the page, the public API and your signed API, and your notes list each place you
  tried.
- Nothing you found shows another account's open orders, its rotation number, or a price,
  volume or order of the open batch. If anything did, your notes say exactly where.

## B4. A records outage, from the outside

- **Kind:** guided
- **Time box:** 20 minutes
- **Tests:** Records 3 (records unavailable); rule 13 (when outcome data is public)
- **Scenario:** `fbx-cert scenario run records-outage`

**Goal.** While the exchange cannot write its records, find what the page and the API tell
you, and whether you can still trade or cancel. Follow the steps the scenario prints.

**Done when**

- Your notes say what the page showed, and what the API answered to an order and to a cancel
  during the outage.
- After it ended, your orders, fills and balance are what you expect, with no fill missing
  and none twice.
- `fbx-cert scenario check <run id>` says pass.

## B5. Right at the seal

- **Kind:** guided
- **Time box:** 20 minutes
- **Tests:** rule 4 (which batch an order joins; changes before the seal)
- **Scenario:** `fbx-cert scenario run seal-edge`

**Goal.** Send orders and cancels in the second before and the second after a seal, and see
which batch each one counted in. Follow the steps the scenario prints.

**Done when**

- Each order you sent shows the batch it joined, and each answer names the same batch.
- An order you cancelled just before the seal never filled in that batch.
- `fbx-cert scenario check <run id>` says pass.

## B6. Move the price with one lot

- **Kind:** guided
- **Time box:** 20 minutes
- **Tests:** rule 9 step 2 (the known cliff)
- **Scenario:** `fbx-cert scenario run cliff`

**Goal.** Try to move a batch's price with one small resting order. Follow the steps the
scenario prints.

**Done when**

- Without your resting lot the batch cleared at R; with it, at R+1. You found both prices and
  their curves on the page.
- Your notes say whether a trader could profit from this, and how.
- `fbx-cert scenario check <run id>` says pass.
