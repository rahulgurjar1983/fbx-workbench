# Market maker

You make markets on other exchanges with ccxt and are trying this one. You use a new Python
virtualenv, `pip install fbx-ccxt`, the `fbx-ccxt` README and your own code. While in this
seat you do not read the spec, the code or the tester kit.

Before you start:

- Start `fbx-verify watch` on your machine and leave it running for the whole session.
- Sign up on the web page with this seat's own email address and authenticator entry, claim
  test funds, and make an API key scoped to trade.
- The crowd runs at its `normal` preset, so there is someone to trade with.

How to work:

- Do the clean cards first, in order, then the guided cards.
- Each card gives a goal and how you know you reached it, never the steps. When its time box
  runs out, write where you got stuck in the notes and go on to the next card.
- Each time you use something you know only from building the exchange, write it under
  "Insider knowledge used".

## M1. Run the sample bot

- **Kind:** clean
- **Time box:** 20 minutes
- **Tests:** Who uses it (market maker); Done when 8 (sample bot from a clean virtualenv)

**Goal.** Get the README's sample bot quoting on this exchange.

**Done when**

- From a new virtualenv, `pip install fbx-ccxt` and your key were all it needed.
- The sample is under 50 lines.
- Its quotes show among your open orders on the page, and at least one filled within the
  time box.

## M2. Run your own ccxt code

- **Kind:** clean
- **Time box:** 30 minutes
- **Tests:** rule 15 (`fbx-ccxt` methods, ccxt error classes)

**Goal.** Run ccxt code you wrote for another exchange, changing only the exchange id and the
keys.

**Done when**

- It fetched the market and your balance, placed, edited and cancelled an order, and read
  your trades, and each result matches what the page shows.
- Your notes list every change you had to make beyond the id and keys, and every ccxt method
  you use that `fbx-ccxt` lacks.

## M3. Pull everything, then recover

- **Kind:** clean
- **Time box:** 25 minutes
- **Tests:** rules 4 and 5 (cancel-all); rule 15 (watermarks, reconciling)

**Goal.** In the middle of a batch, pull all your quotes at once. Then kill your bot, start it
again, and rebuild its open orders and fills from the API alone.

**Done when**

- The cancel-all answer lists every order it cancelled, and none of them filled afterwards.
- After the restart, the bot's open orders and fills equal what the page shows.
- `fbx-verify check` says every reply the bot kept has a watermark on the active chain.

## M4. Does a stale quote get picked off?

- **Kind:** guided
- **Time box:** 70 minutes
- **Tests:** rule 9 step 2 (the batch price favours resting orders); K5 scorecard
- **Scenario:** `fbx-cert scenario run snipe`

**Goal.** See what a sniper earns from your quote when the Coinbase price moves, first on a
planned book and then in 45 minutes of your own quoting. Follow the steps the scenario
prints, then quote both sides for 45 minutes with the crowd's sniper on.

**Done when**

- In the scenario, your sell of 2 lots at R+1 filled at R+3, the sniper's own limit.
- Once 30 more batches have passed after you stop quoting, you read `fbx-verify maker` for
  those 45 minutes: markouts, improvement kept and stale fills. Work M5 during the wait; the
  wait is not part of this card's time box. A markout may show "no data" only where `watch`
  had a gap or Coinbase sent no tick in the 5 seconds before that time.
- Your notes say whether stale quotes cost you, and how much, from those numbers.
- `fbx-cert scenario check <run id>` says pass.

## M5. Tied lots take turns

- **Kind:** guided
- **Time box:** 15 minutes
- **Tests:** rule 11 (rotation)
- **Scenario:** `fbx-cert scenario run tie`

**Goal.** In three batches where you and another maker tie for one lot, see who gets it.
Follow the steps the scenario prints.

**Done when**

- You saw your own rotation number from the seat after each batch, and no other account's.
- You won the tied lot in some of the three batches and not in others.
- `fbx-cert scenario check <run id>` says pass, showing both accounts' numbers moving as the
  rule says.
