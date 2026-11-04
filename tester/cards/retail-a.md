# Retail A: first time

You are trading on this exchange for the first time. You use the web page only, in a new
browser profile, with nothing but the page's own help. While in this seat you do not read the
spec, the code or the tester kit.

Before you start:

- Start `fbx-verify watch` on your machine and leave it running for the whole session.
- Use this seat's own email address and authenticator entry, kept for this seat only.
- The crowd runs at its `normal` preset, so there is someone to trade with.

How to work:

- Do the clean cards first, in order, then the guided card.
- Each card gives a goal and how you know you reached it, never the steps. When its time box
  runs out, write where you got stuck in the notes and go on to the next card.
- Each time you use something you know only from building the exchange, write it under
  "Insider knowledge used".

## A1. Sign up and claim test funds

- **Kind:** clean
- **Time box:** 15 minutes
- **Tests:** Who uses it (retail trader, test assets); Records 1 (account events)

**Goal.** Open an account protected by a second factor, and get today's test funds.

**Done when**

- Signing in asks for your password and then a code from your authenticator app.
- Your balance shows 10,000 test USDT and 0.1 test BTC.
- Asking for test funds a second time today adds nothing.

## A2. Buy 0.01 BTC at a price you choose

- **Kind:** clean
- **Time box:** 20 minutes
- **Tests:** rules 2, 9, 10, 12 and 13

**Goal.** Buy 0.01 BTC, paying no more per BTC than a price you choose, and understand how
the price you paid was set.

**Done when**

- You hold 0.01 BTC more than before. If your order is still resting when the time box ends,
  the card is not done: write down what you saw and why you think it did not fill.
- You found the price you paid, and it is no higher than your limit.
- You found that batch's volume and its two curves.
- Your notes say, in your own words, why the batch cleared at that price, and whether the
  page's explanation made sense to you.

## A3. Cancel in time, and catch a seal

- **Kind:** clean
- **Time box:** 20 minutes
- **Tests:** rule 4 (seal, changes before the seal, next seal time)

**Goal.** Place an order and take it back before it can trade. Then place an order about a
second before a batch closes, and find out which batch it joined.

**Done when**

- The first order shows as cancelled and never filled.
- The page told you when the next batch closes.
- For the second order you found the batch it joined, and whether that was the batch that
  was about to close.

## A4. Find your history and a trade report

- **Kind:** clean
- **Time box:** 15 minutes
- **Tests:** rule 13 (trade reports); rule 15 (order history)

**Goal.** Find everything that has happened to your orders so far, and the public report of
one of your trades. If none of your orders has filled yet, get one filled first; that time
counts in this card's minutes.

**Done when**

- You found one list of every order you placed, changed, cancelled or had filled, in the
  order it happened.
- For one fill, you found its public trade report, and its price, quantity and time match
  your fill.

## A5. Sign out everywhere

- **Kind:** clean
- **Time box:** 10 minutes
- **Tests:** Records 1 (session revoked)

**Goal.** You think someone else may be signed in to your account. Sign out every session
from one place.

**Done when**

- Before you start, the account is also signed in in a second browser profile.
- After you sign out everywhere from the first profile, the second one asks you to sign in
  again on its next action.

## A6. Does waiting earn priority?

- **Kind:** guided
- **Time box:** 15 minutes
- **Tests:** rules 7 and 8 (passive orders first at the same price)
- **Scenario:** `fbx-cert scenario run carry-over`

**Goal.** Find out whether an order that has waited from an earlier batch is filled before a
newer order at the same price. Follow the steps the scenario prints.

**Done when**

- Your buy of 5 lots, placed in the batch before, filled 3 lots and still rests with 2.
- You can explain from what the page shows why your order was filled first.
- `fbx-cert scenario check <run id>` says pass. The check, not the seat, shows that the
  crowd's newer buy at the same price filled none: other accounts' fills are never public.
