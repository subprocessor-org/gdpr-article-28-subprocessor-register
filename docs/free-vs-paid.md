# From free discovery to a maintained register: how the subprocessor.org paid path works

This page explains, in as much detail as the public site gives, how [subprocessor.org](https://subprocessor.org/) goes from free to paid: what you can use without an account, what the free discovery gives you and keeps, the exact moment billing starts, what each paid plan adds, what is never charged, and how to leave.

Everything here was read from [subprocessor.org/pricing](https://subprocessor.org/pricing), [/docs](https://subprocessor.org/docs), [/about](https://subprocessor.org/about), [/how-it-works](https://subprocessor.org/how-it-works) and the home page on 25 September 2026. Prices are in US dollars, excluding VAT, as shown on the pricing page. Check the live pages before relying on any figure.

---

## The short version

| Stage | Cost | You get | You give |
| --- | --- | --- | --- |
| **0. Public register** | Free, no account | Browse 1,284+ businesses' dated sub-processor histories; public API and Atom feeds; ledger verification | Nothing |
| **1. Discovery** | $0, one-off | Your sub-processors found across six sources, reviewed by a named person, as an exportable list you keep | A domain you control, a Google sign-in |
| **Approval of your first list** | Billing starts here, on a paid plan | Your list goes live | A decision |
| **2. Maintained** | $499 / month, or $4,990 / year | Daily re-checks, approval queue, customer notices in your name, objection windows from your DPAs, evidence packs, 250 watched vendors, API key | A subscription |
| **Add-on: DORA register** | Priced against your ICT estate | Subcontracting-chain mapping and register-of-information exports | A walkthrough call |
| **3. Agency** | $1,500 / month | Everything in Maintained, unlimited client workspaces, rollups, white-labelled exports and notices, reseller terms | A conversation ("Talk to us") |

```mermaid
flowchart LR
    A[Public register<br/>free, no account] --> B[Free discovery<br/>six sources, named reviewer]
    B --> C{Approve your<br/>first list?}
    C -- "No: keep the list,<br/>pay nothing" --> K[Exported list,<br/>public register page]
    C -- "Yes, on Maintained" --> D[Maintained<br/>$499/mo or $4,990/yr]
    D --> E[DORA register add-on]
    D --> F[Agency<br/>$1,500/mo]
    D -- "Cancel any time" --> X[Full history exported,<br/>page marked not maintained]
```

---

## Stage 0: the public register (free, no account)

The register at [subprocessor.org/register](https://subprocessor.org/register) is free to read with no account, and the site states it will stay open whether or not you ever buy anything. The About page explains the reasoning: charging for the record would make it a worse record, and the argument for trusting it is that anyone can check it.

What is included at this stage:

- **Business pages** with each business's current list and dated history. The site's footer counters on the day of reading showed 1,284 businesses, 1,187 pages checked in the previous 24 hours and 4,110 dated changes on record (web-sourced, from the site's own counters).
- **Live changes** at [/changes](https://subprocessor.org/changes): every list that moved.
- **The sub-processor index** at [/entities](https://subprocessor.org/entities): every named entity and which businesses name it.
- **By country** and **fourth-party chain** browsing.
- **The public API**, no key: `GET /v1/register/companies`, `/v1/register/{domain}`, `/changes`, `/history?at=`, `/feed.atom`, `/v1/entities`, `/v1/entities/{slug}/named-by`, `/v1/changes`, and `GET /v1/ledger/{row}` for verification.
- **Rate limits** for unauthenticated callers: 60 requests a minute, burst 120. Conditional reads that answer 304 do not count.

If your company is already listed, you can [claim your page](https://subprocessor.org/register/claim) and verify it, or [suggest a correction](https://subprocessor.org/register/claim#correct); the site says every correction is logged.

**Who stops here:** anyone who only needs to look up or watch a handful of vendors' published lists. The scripts in this repository ([`snapshot.py`](../examples/register/snapshot.py) and the [GitHub Action](../examples/github-actions/register-snapshot.yml)) are built entirely on this free layer.

**What this stage cannot do:** anything about your own business. It reads what other companies publish; it does not assemble, review or maintain your list.

---

## Stage 1: free discovery

### How it starts

1. Go to [subprocessor.org/scan](https://subprocessor.org/scan) and enter your domain.
2. Sign in with Google. Nothing to install.
3. Optionally send what you already have: a vendor spreadsheet, a procurement export, DPAs or order forms. The FAQ says a domain is genuinely all that is needed; the rest is read alongside what they find.

The site will not publish a scan of a domain the requester does not control (stated on the About page).

### What happens

- **Six sources are read separately:** legal pages and DPA annex; mail and DNS records (MX, SPF, CNAME chain); response headers (content-security-policy); consent tooling; your spreadsheet or procurement export; contracts you send.
- **Everything converges into one candidate pool.**
- **A named reviewer** de-duplicates names, resolves false positives and classifies scope: what plausibly touches customer data inside your product versus website or marketing tooling.
- **The result lands in your approval queue**, each item with its source attached. You can accept it, exclude it with a reason recorded, or ask the reviewer why they classified it that way.

The site banner states a typical turnaround of one working day (web-sourced; a stated typical figure, not a guarantee).

### What you keep

From the pricing page's Discovery column:

- Discovery across all six sources, reviewed by a named person
- Your own spreadsheet reconciled against what was found
- An exportable list with every source
- A page on the public register
- Unlimited seats; reviewer replies on a best-effort basis; self-serve onboarding

The pricing page states there is nothing to cancel and no obligation to continue. The phrase used across the site is "yours to keep either way".

### What discovery does not include

From the comparison table, the Discovery column has none of: publishing at your own address, embed and API access for your list, customer subscriptions, notices in your name, daily re-checks, the approval queue for changes, objection windows, the notice inbox, integrations, the decision log, evidence packs, vendor monitoring, or chain mapping. It runs **once**.

That last point is the whole reason the paid plan exists. A discovery is a correct list on one day. An auditor asks for twelve months.

---

## The conversion point: approving your first list

This is the most important detail of the model, and the pricing page states it plainly in its billing FAQ: **billing starts when you approve your first list, not when you submit your domain.**

In sequence:

1. You submit your domain. **Not billed.**
2. Discovery runs and a reviewer works through it. **Not billed.**
3. The list is sent to you to review. **Not billed.**
4. If you stop here, you keep the list and pay nothing.
5. If you choose Maintained and approve your first list, the subscription starts.

The Maintained card on the pricing page carries the same line: only billed once you approve your first list.

Approval is also the privacy gate. Nothing about your business is published and no customer of yours is contacted until you have seen the list and approved it. The About page says this is not a setting.

**Why this matters to a buyer:** you see the full quality of the work, including how the reviewer handled duplicates and scope on your own stack, before any money moves. You are deciding on evidence, not on a demo.

---

## Stage 2: Maintained ($499 a month)

The pricing page describes Maintained as the plan for most businesses: the list is kept current, you are brought what moved, your customers are told on your behalf, and the evidence is held for the audit.

### Billing

- **$499 a month**, billed monthly, or **$4,990 a year**. The FAQ describes annual as two months free ($4,990 rather than $5,988), same product.
- You can switch to annual mid-term, with the balance credited.
- Prices exclude VAT (see [Tax and currency](#tax-and-currency)).

### What it adds, grouped by the job it does

**Keeping the list current**

- Daily re-check of your whole stack, across the sources found in discovery.
- Presentation changes discarded before comparison; only the entity hash can raise an alarm (see [how-it-works](https://subprocessor.org/how-it-works)).
- Published at your own address, embeddable on your site or trust centre, and available over the API.

**When something changes: the five-step flow shown on the home page**

1. **Spotted.** The daily re-check finds a real difference.
2. **Confirmed by a reviewer.** Real movement, or a page rebuild dressed up as one? A person decides before you are involved.
3. **Waiting for you.** It sits in your queue with the evidence attached. Nothing is public and no customer has been told.
4. **Published and announced.** On approval, your page updates with the date and the notice goes to your subscribers in your name.
5. **Recorded for the audit.** The change, your decision and who made it land in the evidence pack automatically.

**Contracts and deadlines**

- **Objection windows from your own DPAs.** Upload the contracts; the notification clause is extracted, a reviewer confirms it, and every countdown uses your contractual window. The FAQ says uploaded DPAs are encrypted at rest, used only to extract the clause, read by your assigned reviewer, and that deleting the contract deletes the extracted clause too.
- **Notice inbox.** Forward vendor notices to your own address on the platform; each is matched to the change and the gap between the page moving and the email arriving is recorded.

**Evidence**

- **Decision log:** accepted, objected, escalated, and by whom.
- **Dated evidence packs** for any date range: PDF, CSV and a manifest an auditor can verify.
- **Ledger verification** stays public on every plan.

**Watching other vendors**

- **Up to 250 vendors** monitored daily. The FAQ defines one vendor as one company on your watchlist, however many pages are read to keep it current: a vendor publishing across four pages and a PDF still counts once. Entities on your *own* list are not counted at all.
- **Fourth-party chain mapping** (listed as included in Maintained on the pricing comparison table).

**Integrations and API**

- Slack, Teams, email and signed webhooks.
- An API key: 600 requests a minute, burst 1,200.
- Webhook events documented: `discovery.completed`, `change.detected`, `change.quarantined`, `change.published`, `window.opening`, `window.closing`, `notice.received`. See [api-notes.md](api-notes.md).

**People**

- Unlimited seats.
- Reviewer replies within one working day.
- Guided onboarding.

### Who should move to Maintained

| Signal | Why it points here |
| --- | --- |
| An auditor, customer or regulator has asked for the record over a period | Discovery is one day; Maintained starts the dated history |
| You are a processor with customers on a general authorisation | You owe them notice of changes; Maintained sends it after your approval and logs it |
| You have DPAs with objection windows you cannot track by hand | Clauses extracted from your contracts, human confirmed |
| You rely on more vendors than you can re-read every week | 250 watched daily, alerts on real movement only |
| Your team wants to stop owning the spreadsheet | The list, the history and the evidence are held for you |

The site's point that the dated history starts from the day you join is worth taking literally: every month you delay is a month the record cannot cover.

---

## Add-on: the DORA register of information

For financial services, the pricing and home pages offer subcontracting-chain mapping and register-of-information exports, scoped to the annual submission cycle. Per the comparison table it is an **add-on to Maintained** and **included in Agency**.

Pricing is not a published figure: the site says it is priced against the size of your ICT estate rather than a seat count, because that is what drives the work. The route in is [Arrange a walkthrough](https://subprocessor.org/for/financial-services).

---

## Stage 3: Agency ($1,500 a month)

For DPO firms and consultancies carrying sub-processor work across a book of clients.

### What it adds over Maintained

- **Unlimited client workspaces**, each with its own list, queue and evidence.
- **Cross-client rollups** in one view.
- **White-labelled exports and notices**, so the pack an auditor sees is in your firm's name.
- **Client-scoped API tokens** and a higher rate limit (2,400 requests a minute, burst 4,800, per the docs).
- **Unlimited watched vendors** (Maintained is capped at 250).
- **DORA register export included.**
- **Reseller terms and onboarding**; reviewer replies the same working day; hands-on onboarding.

Clients do not need their own accounts. If a client later wants to take its workspace over directly, the pricing FAQ says the workspace transfers with its full history rather than starting again.

### How to buy it

Agency is not a self-serve checkout; the pricing page's button is **Talk to us**. The API documentation lists the Agency workspace endpoints under "not built yet", so plan any integration around the Maintained API and ask about the Agency roadmap directly.

### Who should move to Agency

- You advise more than one controller or processor and bill hours for this work.
- You need exports and notices in your firm's name.
- You watch more than 250 vendors.
- You need DORA exports without buying the add-on per client.

---

## What is never charged

The pricing page lists four things it will never charge for, with the reasoning:

| Never charged | The site's reasoning |
| --- | --- |
| **Alerts** | Metering alerts creates a reason to raise more of them, and a reason for you to want fewer. |
| **Seats** | The person answering the auditor is rarely the person who signed the DPA; both need access. |
| **Your own history** | Every dated record stays available, and leaves with you if you go. |
| **Reading the register** | The public register is free with no account, whether or not you buy. |

Pricing is per business, not per alert.

---

## Cancelling and leaving

From the billing FAQ:

- Cancel from the settings page, any time, with no call.
- Your dated history exports in full: PDF, CSV and the manifest.
- Your register page stays live, marked as **no longer maintained** rather than quietly going stale.

---

## Tax and currency

From the billing FAQ: prices are shown excluding VAT; VAT is applied at checkout based on your billing country; a valid EU VAT number reverse-charges. The FAQ also says invoicing is in pounds and that card payments in other currencies are converted by your issuer, while the pricing page headline shows prices in US dollars. If the currency on your invoice matters to your procurement process, confirm it before you subscribe.

---

## Where the money goes

The pricing page explains the price by splitting the work into three layers:

| Layer | What it is | Cost to run |
| --- | --- | --- |
| **The machine** | Fetch, normalise, hash, compare | Cheap and deterministic |
| **The person** | Merge names, classify scope, decide what a rebuild really is | The expensive part, and what you are buying |
| **The record** | Hash-chained, dated, exportable | What survives the audit |

The site's own comparison: generic page monitoring sells for a few pounds a month and is worth that, but cannot tell you whether a movement matters or give an auditor a record they can verify.

---

## Deciding whether to pay: a worksheet

The numbers below are **your own estimates**, not figures from subprocessor.org. Fill them in honestly.

| Line | Your estimate |
| --- | --- |
| A. Vendors you would need to re-read regularly | ____ |
| B. Minutes to re-read one vendor's list and compare it properly | ____ |
| C. Re-reads per vendor per month | ____ |
| D. Hours a month on re-reading: A x B x C / 60 | ____ |
| E. Hours a month on notices, windows, decisions and evidence | ____ |
| F. Loaded hourly cost of the person doing it | ____ |
| G. Monthly cost by hand: (D + E) x F | ____ |
| H. Maintained monthly price | $499 (or $4,990 / 12 on annual) |

**Illustrative example only, not a measurement:** 80 vendors, 10 minutes each, re-read weekly (about 4 times a month) is roughly 53 hours a month before any notices or evidence work. At any plausible professional hourly cost that is well above line H. Your figures will differ; the point of the worksheet is to make the comparison with your own numbers, and to remember that the hand-built version still lacks a named second reviewer and a verifiable ledger.

---

## How this guide maps onto the path

Each step of the [main guide](../README.md) shows the by-hand method first and the subprocessor.org option second. This is where each one lands:

| Guide step | Free option | Paid option |
| --- | --- | --- |
| 1. Discover | Free discovery (six sources, reviewer) | |
| 2. Candidate pool | Included in free discovery | |
| 3. Reviewer resolves | Included in free discovery | Faster reviewer replies on paid plans |
| 4. Dated change log | Public register API for vendors' lists | Maintained: your own list, re-checked daily |
| 5. Watch vendors | Public register, Atom feeds, this repo's scripts | Maintained: 250 watched with alerts; Agency: unlimited |
| 6. Objection windows | | Maintained: windows from your DPAs |
| 7. Customer notices | | Maintained: subscribers, sent in your name |
| 8. Audit export | Public ledger verification | Maintained: evidence packs; Agency: white-labelled |
| DORA | | Add-on on Maintained, included on Agency |

---

**Start with the free part.** A discovery costs nothing, is reviewed by a person, and is yours to keep whether or not you continue. [Start a discovery](https://subprocessor.org/scan) or [compare the plans](https://subprocessor.org/pricing).
