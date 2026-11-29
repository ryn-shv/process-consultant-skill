# Automation Playbook

Use this in Stage 4 to classify each step, pick the right tool, estimate savings and prioritise. Recommend only tools marked available in `tool-catalog.md`. Flag the rest as "confirm availability".

## Contents
1. Categories in detail
2. Decision rules (choosing a category)
3. Finance step patterns: archetype → recommended approach
4. Savings estimation heuristics
5. Prioritisation
6. Anti-patterns to avoid

---

## 1. Categories in detail

| Code | Category | What it means | Typical residual human effort |
|---|---|---|---|
| ELIM | Eliminate | Stop doing it. Nobody uses the output, it duplicates another report, or it's a legacy step | 0 |
| STD | Standardise / fix upstream | Change the input or the rule so the downstream pain goes away: a standard template, a scheduled report, an agreed cut-off, a single source of truth for mappings | Small, one-off change effort |
| AI | Automate with AI | A ChatGPT skill handles unstructured or language-heavy work: reading emails and PDFs, extracting tables, classifying, drafting commentary, summarising, generating slides from data | Review the output (10–30% of the original time) |
| PY | Automate with a script | Deterministic logic run by Python, either inside ChatGPT's data-analysis sandbox via a skill, or locally / on a server where allowed: merge files, map, pivot, calculate variances, reconcile, format Excel, build charts | Upload inputs + review the check results (5–15%) |
| SYS | System / integration | Use features of existing systems: scheduled ERP or EPM reports, Power Query refresh, Power BI dataflows, Power Automate flows, RPA, native reconciliation tools | Monitoring and exceptions (0–10%). Needs admin or IT |
| AST | AI-assisted human | Judgement stays with the person. AI pre-reads, flags anomalies, drafts options, checks consistency | 50–80% (AI speeds it up and improves quality) |
| MAN | Keep manual | Approvals, accountability decisions, sensitive conversations, negotiations | 100%, but the step can be made smoother (checklists, better inputs) |

**AI or PY?** If the same input should always give the same output, and the logic can be written as rules, use **PY**: it's repeatable, testable and auditable. Use **AI** when the input is unstructured or the output is language. Many good designs combine them: a skill where AI reads messy emails into a table, a script does the maths and checks, and AI drafts the narrative from the script's output.

---

## 2. Decision rules

Apply them to each step in this order:

1. Is the output used by anyone or any later step? If no → **ELIM**.
2. Is most of the pain caused by inconsistent inputs, late inputs or undocumented rules? If yes → **STD** first (you can automate as well, after fixing it).
3. Does it involve an approval, sign-off, or a decision someone is accountable for? If yes → **MAN** (or **AST** if preparation can be automated).
4. Does it need professional judgement (accrual estimates, explaining an unusual variance, assessing risk)? If yes → **AST**.
5. Is the logic rule-based and deterministic? If yes:
   - and the existing system can do it natively (scheduled report, built-in rec matching) → **SYS** if available
   - otherwise → **PY**
6. Is the input unstructured or the output language? If yes → **AI**.
7. Is it moving data between systems on a schedule without a person? → **SYS** (Power Automate, RPA, integration). Note that ChatGPT alone doesn't run unattended on a schedule.

When two categories fit, pick the one the user can implement soonest (horizon *Now*). List the more robust option as the *Later* upgrade.

---

## 3. Finance step patterns

| Step archetype | Common pain | Recommended approach | Validation check |
|---|---|---|---|
| **Export data from ERP/EPM** (SAP, Oracle, NetSuite, Adaptive, Anaplan, OneStream, Hyperion) | Logging in, running reports, same parameters every time | STD: saved report variant / scheduled export to a shared folder → SYS: direct connection via Power Query or a data feed. Now: user exports, skill does the rest | Row count, period, entity list, total vs TB |
| **Collect files from contributors via email** | Chasing, late, inconsistent formats | STD: standard submission template + cut-off + named SharePoint folder. AI: skill uses the mail connector to find submissions by subject or sender and list what's missing. AI: drafts chaser emails. SYS: Power Automate saves attachments to a folder automatically | Checklist of expected submitters vs received |
| **Extract data from PDFs, emails or invoices** | Re-keying | AI skill extracts into a table; PY validates totals | Extracted total vs document total; confidence flags |
| **Consolidate many Excel files** | Copy-paste, broken links | PY: script merges all files in a folder or upload into one table, standardises columns | Sum of parts = consolidated total; file count |
| **Map accounts / cost centres to reporting lines** | Mapping held in someone's head or a messy tab | STD: maintain one mapping table (Excel/SharePoint) owned by someone. PY: apply the mapping; list unmapped items as exceptions | Zero unmapped items, or an exception list |
| **FX conversion** | Rates pulled by hand | PY with a rate table input; STD a single rate source | Rates match the treasury source; totals convert both ways |
| **Calculate variances (BvA, FvA, PY)** | Manual formulas, errors | PY: compute variances with materiality flags | Totals tie; recomputation check |
| **Reconciliations** (bank, intercompany, sub-ledger to GL) | Matching by hand | PY matching (exact, then rule-based tolerances); SYS if a rec tool exists (BlackLine, Trintech); AST for investigating breaks | Matched + unmatched = total; aged breaks list |
| **Write variance commentary** | Blank page, chasing BUs for reasons | AST/AI: skill drafts commentary from the variance table + BU notes + last period's commentary; human edits. STD: BU input template with a "reason" field | Every flagged variance has commentary; numbers in text match the table (PY check) |
| **Build the slide deck** | Copy-pasting charts, formatting | PY/AI: skill fills the corporate template (python-pptx) with charts and tables from the data, keeping the layout; AI drafts headlines | Every number on a slide traces to the data table; slide count; template intact |
| **Build an Excel reporting pack** | Manual refresh, formatting | PY: script writes the formatted pack; SYS: Power Query refresh | Pack totals = source |
| **Review & approval** | Version churn, email back-and-forth | MAN with AST: AI pre-review checklist (consistency, unexplained variances, typos). STD: a single file location + version log | Sign-off evidence retained |
| **Distribute** | Manual emails | AI: draft the distribution email; SYS: Power Automate send. Now: skill drafts the email and the user sends it | Distribution list check |
| **Answer follow-up questions** | Going back into the data | AI: a ChatGPT project or skill with the period's data loaded for Q&A; drill-down tables prepared upfront | — |
| **Chase / status tracking** | Manual tracking | AI: status summary from the checklist; STD: shared tracker (SharePoint list / Excel) | — |
| **Journal preparation** | Manual calculation, upload template | PY: calculate and build the upload file; MAN: approval in the ERP (keep segregation of duties) | Debits = credits; ties to support |
| **Accrual estimates** | Gathering info from many owners | AI: collate PO, receipt and email inputs; PY: calculate; AST: judgement | Movement analysis vs prior period |
| **Forecast roll-forward** | Manual copying of actuals into the forecast | PY: roll forward and lock actuals; SYS: EPM feature | Actuals in forecast = actuals reported |

---

## 4. Savings estimation heuristics

- **Baseline** = hands-on minutes per run from the user (ask for a range and use the midpoint). Waiting time doesn't count as effort, but it matters for elapsed time.
- **Future** = residual time from the table in section 1 + time to upload or trigger + review. Use the conservative end in the first estimate.
- **Annual hours saved** = (baseline − future) × runs per year / 60.
- **Elapsed time**: identify the critical path. Savings on steps that aren't on the critical path don't shorten the close.
- **Upstream fixes (STD)**: credit the saving to the step where the time is actually saved (often a downstream step, or the contributors' own step), and explain the link in `enables`. Never count the same minutes twice.
- **Learning curve**: assume the first 1–2 cycles save about half the eventual amount.
- **Confidence**: High (rule-based, sample data seen), Medium (rule-based, no sample yet), Low (depends on others changing behaviour or on tools that haven't been confirmed).
- Optional $ value = hours × loaded hourly cost, only if the user gives a cost rate. Don't invent one.

---

## 5. Prioritisation

Score each opportunity:
- **Impact** (High / Medium / Low): annual hours saved, error or risk reduction, elapsed-time reduction on the critical path, how painful it is for the user.
- **Effort** (Low / Medium / High): build effort + dependencies + change management.

| | Low effort | High effort |
|---|---|---|
| **High impact** | **Quick wins** → do Now | **Major projects** → plan Next/Later |
| **Low impact** | **Fill-ins** → bundle with quick wins | **Deprioritise** |

Upstream standardisation (STD) often has high impact and low build effort but needs other people's agreement. Show it as a quick win with a dependency on stakeholders.

---

## 6. Anti-patterns to avoid

- Automating a step that should be eliminated.
- Using AI for arithmetic, totals or reconciliations instead of code.
- Building a separate skill for every tiny step.
- Recommending tools the organisation doesn't have.
- Removing review steps to claim savings.
- Assuming an inbox connector or scheduled automation exists without checking the tool catalog.
- Building automations that depend on one person's undocumented knowledge. Write the rules (mappings, thresholds) into the skill's assets so anyone can run it.
- Promising "fully automated" when the realistic outcome is "a 2-hour task becomes 15 minutes of upload and review". The second claim is still very good, and it's honest.
