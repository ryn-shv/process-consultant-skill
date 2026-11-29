# Interview Guide

Use this guide in Stage 2 (and in live voice interviews) to get an accurate, complete picture of the process quickly. Choose questions based on the gaps in the coverage checklist. Don't read the bank out in order.

## Contents
1. Reading a narration transcript
2. The playback format
3. Question bank by dimension
4. Finance-specific probes
5. Questions that uncover hidden effort
6. Live voice interviewing
7. Handling difficult situations
8. Example: transcript → playback → round 1

---

## 1. Reading a narration transcript

Do these passes in order:
1. **Find the boundaries.** What triggers the process (calendar date, system event, email from someone, a request)? What is the end point (deck sent, file uploaded, sign-off received)?
2. **Pull out actions.** Every verb about the user or a colleague doing something: download, export, copy, check, email, chase, reconcile, map, update, format, review, send, upload, approve. Each one is a candidate step.
3. **Pull out objects.** Files, reports, systems, templates, mailboxes, folders. These become inputs, outputs and systems.
4. **Pull out effort and pain.** Phrases like "takes ages", "always late", "I have to redo", "manually", "copy paste", "it breaks", "nobody else knows how". These are where the opportunities are.
5. **Pull out people.** Who sends, who receives, who approves. These become swimlanes and handoffs.
6. **Rebuild the order.** Narrators jump around. Order steps by dependency (what has to exist before this step can happen), not by when they were mentioned.
7. **Note what's missing.** Use the coverage checklist and the matching process in `finance-process-library.md`.

**Transcript quirks:**
- Self-corrections: the latest statement wins. If it's unclear which version is right, ask.
- Speech-to-text errors on system or company names ("sap" for SAP, "one stream" for OneStream, "hyperion", "net suite"). Normalise them, and confirm if unsure.
- "We" can mean the user or the team. Confirm who actually does the step.
- Numbers said in passing ("like forty files", "half a day") are useful estimates. Capture them.

---

## 2. The playback format

```
**Here's what I heard — correct anything that's off.**

**Process:** Monthly budget vs actuals pack for the APAC region · triggered by GL close (WD+3) · due to CFO by WD+6 · final output: 15-slide PPT + Excel backup.

**Collect**
1. Export GL actuals from SAP (cost-centre level)
2. Download budget/forecast from Adaptive
3. Receive BU adjustments via email from ~8 BU controllers
**Prepare**
4. Combine into master Excel, map accounts to reporting lines
...
**Report**
9. Update PPT charts & tables, write commentary
10. Email to CFO; answer follow-ups

**Not sure about yet**
- Does anyone review the pack before the CFO sees it?
- How do you handle BU files that arrive late or in the wrong format?
- Is the account mapping kept in a file, or in your head?
```

---

## 3. Question bank by dimension

Pick the questions with the most value. Don't send more than 6 per round.

**Context & purpose**
- What decision or requirement does this process support? What happens if it's late or wrong?
- Who receives the final output, and what do they actually look at?
- How often does it run? Are there variations (quarter-end, year-end, budget season)?
- What's the deadline, and what usually threatens it?

**Trigger & boundaries**
- What exactly starts it: a date, a system event, an email?
- Where does your part end, and who picks it up after you?

**Each step (SIPOC: supplier, input, process, output, customer)**
- Where does this input come from, and in what format (system export, Excel, PDF, email body)?
- What do you do to it: filter, map, calculate, check, reformat?
- How long does it take hands-on? How long do you wait for it?
- What does the output look like, and who uses it next?
- Which system or tool do you use? Do you log in, export, or copy and paste?

**Volumes**
- How many entities, BUs, files, accounts, cost centres, rows, slides?
- How many contributors send you inputs?

**Exceptions & rework**
- What goes wrong most often? How often (every cycle, a few times a year)?
- What happens when an input is late, missing or in the wrong format?
- How many review loops happen before sign-off? What usually changes?

**Controls & governance**
- Who reviews or approves, and what do they check?
- Is any of this a SOX or key control? Is evidence retained? Where?
- Does any step feed the general ledger, external reporting, tax filings or payments?

**Data & systems**
- Is any of this data restricted (personal data, payroll, price-sensitive results)?
- Do you have direct access to the source systems, or do you depend on someone else for extracts?
- Which tools do you have access to (Excel add-ins, Power Query, Power BI, Python, ChatGPT connectors)?

**Pain & aspiration**
- If you could wave a wand, which step would disappear?
- What would you do with the time saved?
- Has anyone tried to automate this before? What happened?

---

## 4. Finance-specific probes

Use these when the process type matches. They reveal effort people tend to leave out.

| Topic | Probe |
|---|---|
| Mapping | "How do you map accounts or cost centres to reporting lines? Is the mapping in a file? How often does it change and who maintains it?" |
| Contributor inputs | "Do all BUs use the same template? How many arrive late, or need fixes?" |
| Reconciliation | "After combining everything, how do you know it's complete and correct? Do you tie out to the TB or the source system?" |
| Variance analysis | "What threshold makes a variance worth explaining? Where do the explanations come from — you, or the BU?" |
| Commentary | "Do you write commentary from scratch each month or edit last month's? Who reviews the wording?" |
| FX | "Are there multiple currencies? Which rates (average, closing, budget), and where do they come from?" |
| Versions | "How many versions of the pack go back and forth before it's final? How do you track changes?" |
| Late adjustments | "What happens when a late journal or adjustment comes in after you've built the pack?" |
| Decks | "Is there a fixed template? Are charts linked to Excel or pasted as pictures? How many slides change each cycle?" |
| Distribution | "Who gets it, how (email, SharePoint, Teams), and does anyone ask follow-up questions that send you back into the data?" |
| Hierarchies | "Do the entity or cost-centre hierarchies change during the year? How do you pick up changes?" |
| Period-end timing | "Which working day does each step happen on? Which steps are on the critical path?" |

---

## 5. Questions that uncover hidden effort

Narrators consistently under-report these:
- **Waiting and chasing.** "How much time goes on chasing people for inputs?"
- **Checking.** "After you build it, how long do you spend checking it?"
- **Formatting.** "How long do the formatting and tidy-up take?"
- **Re-work.** "When the reviewer comes back with changes, how long does that round take?"
- **Knowledge.** "If you were off sick, could someone else run this? What would they get stuck on?"
- **The bad month.** "What does it look like in the worst month — year-end, or a reorg?"

---

## 6. Live voice interviewing

- One question per turn. Keep your speaking turn under about 15 seconds.
- Go in order through the process: trigger → first step → … → final output → after it's sent.
- At each step ask: *where from → what you do → how long → what goes wrong → where it goes next*.
- Paraphrase every 3–4 steps so the user can correct you.
- Don't read lists or tables aloud. Summarise ("I've got about eight steps so far across collecting, preparing and reporting").
- When done: *"Great — I've got enough. End the voice chat and type 'build my map'; I'll show you the full flowchart and analysis."*

---

## 7. Handling difficult situations

| Situation | Approach |
|---|---|
| User is vague ("I just do the numbers") | Ask them to describe the last time they did it, step by step, and what they opened first |
| User describes the ideal SOP, not reality | "Is that how it went last month? What was different?" |
| Several processes mixed together | Name them, ask which to map first, and park the others in open questions |
| Process is huge (more than about 25 steps) | Map it at phase level first, then zoom into the 1–2 heaviest phases |
| User wants to skip questions | Proceed with assumptions marked in every output, and ask them to validate at the map stage |
| Sensitive data mentioned | Say you only need the structure (column headers, sample rows with dummy values), not real figures |
| User is anxious that automation threatens their job | Present it as removing low-value work and putting the time into analysis and business partnering; keep the human as owner and approver |

---

## 8. Example: transcript → playback → round 1

**Transcript excerpt (as dictated):**
> "ok so um every month after the close, like WD3, I pull the actuals from SAP, it's the FBL3N, no actually the cost centre report KSB1, and then I get budget from Adaptive. then the BU guys send me their adjustments on email, there's like eight of them and half of them are late every single month. I put all of that into my master file and I have this mapping tab that maps the GL accounts to our P&L lines, and then I do the variances and write the commentary and then the deck, which is the worst part honestly, copy pasting charts. Then it goes to my manager for review and then the CFO."

**Round 1 questions:**
1. Roughly how long does each part take: SAP + Adaptive extracts, consolidating BU emails, the master-file update, variances + commentary, the deck?
2. Do the 8 BU files use one common template, or does each look different?
3. When BU files are late, do you wait (blocking everything) or build the pack and add them later?
4. What does your manager check in their review, and how many rounds of changes are typical?
5. How do you decide which variances need commentary (a % or $ threshold)?
6. Is the deck template fixed (same slides every month), and are the charts linked to Excel or pasted as images?
