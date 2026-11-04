# Auditor

You audit this exchange's records for a regulator. You have no trading account. You use the
read-only audit role on both record buckets, the day's export, the repo's RTS 2025/416 field
file, `fbx-audit` and its README, and what `fbx-verify watch` stored during the other seats'
sessions. You have no database access. While in this seat you do not read the spec, the code
or the tester kit.

Before you start:

- Work this seat last, after Retail A, Retail B and the maker, so their records exist.
- Check that the audit role can read and list the buckets and nothing more.

How to work:

- Do the clean cards first, in order, then the guided card.
- Each card gives a goal and how you know you reached it, never the steps. When its time box
  runs out, write where you got stuck in the notes and go on to the next card.
- Each time you use something you know only from building the exchange, write it under
  "Insider knowledge used".

## R1. Export a day

- **Kind:** clean
- **Time box:** 70 minutes
- **Tests:** Records 9 (export, field file)

**Goal.** Export one full day of records, and check that every field RTS 2025/416 asks for is
either supplied or marked not applicable. The export may take up to an hour; read the field
file while it runs.

**Done when**

- The day exported as JSON lines in under an hour.
- The field file lists every field number of the RTS, each naming the record field that
  supplies it or marked not applicable with a reason.
- Every supplied field is filled in each exported record of a type that carries it.
- Your notes list every "not applicable" reason you would not accept from a venue.

## R2. Run the audit

- **Kind:** clean
- **Time box:** 25 minutes
- **Tests:** K7 (`fbx-audit`)

**Goal.** Run `fbx-audit` over that day and read its report.

**Done when**

- It ran with only the audit role, the export and what `watch` stored.
- Every check passed, or each failure is in your notes with the first bad record it names.
- Your notes say what the report does not cover.

## R3. Trace one fill

- **Kind:** clean
- **Time box:** 25 minutes
- **Tests:** Records 1, 2 and 5 (records, positions, hash chain); rule 13 (trade reports)

**Goal.** Take one of Retail A's fills (or, if Retail A has none, any seat's) and trace it
from the order through the batch outcome and the public trade report to the archived record
in the bucket.

**Done when**

- You found the order's accept record, the seal and outcome records of its batch, and its
  trade report, each with its journal position.
- The report's price, quantity and time equal the outcome record's.
- The segment holding the outcome is under Object Lock in compliance mode, by S3's own
  retention data, and the hash chain through these records is unbroken.

## R4. After two faults

- **Kind:** guided
- **Time box:** 60 minutes
- **Tests:** Records 3 (records outage, backup); rule 13 (late reports, incident records)
- **Scenario:** `fbx-cert scenario run records-outage`, then `fbx-cert scenario run backup-block`

**Goal.** After a records outage and a blocked backup, find what the records say happened,
and whether each late trade report is classified as it should be. Follow the steps each
scenario prints.

**Done when**

- You found the incident records for both runs.
- Each trade report from the outage that came out late has one "trade report late" record
  with both its times, and `fbx-audit` agrees with every report's timing class.
- After the backup block, the first hourly check after the undo finds every object of the
  primary bucket in the backup. If it has not run when the time box ends, note the run id
  and read the result the next day; the card is done only then.
- `fbx-cert scenario check <run id>` says pass for both runs.
