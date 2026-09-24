# Audit evidence checklist: the twelve-month sub-processor record

Use this to assemble a pack before the auditor asks. Each item says what to include and where it comes from in this repository's templates.

## 1. The register at both ends of the period

- [ ] `register.csv` as it stands today
- [ ] The register as it stood on the first day of the period (from your git history or a saved snapshot; for vendors in the public register, `snapshot.py --as-of YYYY-MM-DD`)

## 2. Every change in the period

- [ ] `change-log.csv` filtered to the period
- [ ] For each row: detection date (UTC), what changed, which source it was seen in, and whether the record was `maintained` or `observed`

## 3. Every decision in the period

- [ ] `decision-log.csv` filtered to the period
- [ ] For each row: decision, who made it, when, and the evidence reference
- [ ] Every excluded candidate has a scope reason

## 4. Notices, both directions

- [ ] Notices you sent to customers, with dates and recipient counts
- [ ] Notices you received from vendors, with dates
- [ ] For each vendor change: the date the list moved against the date the notice arrived

## 5. Objection windows

- [ ] Each window that ran: the clause it came from, when it opened, when it closed
- [ ] Whether each decision landed inside its window (`within_window`)
- [ ] Any objection letters sent, and replies received

## 6. Method statement

- [ ] Which sources you read (legal pages, DNS and mail, headers, consent tooling, spreadsheet, contracts)
- [ ] How often each is re-read
- [ ] How you avoid false positives (normalising before comparing; comparing the entity set, not the page)
- [ ] Who reviews, and how scope is decided

## 7. Integrity

- [ ] How the auditor can tell the record was not rewritten afterwards: git history at minimum; hash-chained or third-party-verifiable records are stronger
- [ ] If you use subprocessor.org: evidence pack manifest, and ledger rows the auditor can check themselves at `GET https://api.subprocessor.org/v1/ledger/{row}` with no account

## 8. DORA (financial entities)

- [ ] Subcontracting chain beneath each ICT provider, with `parent_provider` and `chain_depth`
- [ ] Processing locations at each level
- [ ] Dates on chain changes, not only first-level changes
