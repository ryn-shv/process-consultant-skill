# Tool Catalog

> **Maintainers:** this file is the organisation's list of tools the skill may recommend. Update the **Status** column for your company (Available / On request / Not available / Unknown) and add internal tools. The skill recommends **Available** tools first, labels **On request** tools as dependencies ("Next" horizon), never recommends **Not available** tools, and treats **Unknown** as "confirm availability" with a ChatGPT-only fallback.
>
> Default shipped values: core ChatGPT Enterprise features and Excel/PowerPoint are assumed **Available** (the skill is running in ChatGPT Enterprise and finance teams use Office). Everything else starts **Unknown** until the maintainer confirms it.
>
> Last reviewed: _[date]_ · Owner: _[Finance Transformation / CoE]_

## Contents
1. ChatGPT Enterprise capabilities
2. Microsoft 365 / productivity
3. Finance systems (ERP / EPM / close)
4. Automation & integration
5. Data & analytics
6. Internal tools (add yours)
7. Known capability limits (read before recommending)

---

## 1. ChatGPT Enterprise capabilities

| Tool | Use for | Status | Notes |
|---|---|---|---|
| Skills | Reusable multi-step procedures with scripts and templates | Available | Admins control who can create, share or publish skills |
| Projects | Keeping files, instructions and chats together for a recurring process (e.g., "Monthly BvA pack") | Available | Good home for each cycle's files and Q&A |
| Data analysis (Python sandbox) | Running scripts on uploaded files: Excel, CSV, PPTX, charts | Available | Runs on uploaded files only; no access to internal systems |
| Canvas | Drafting and editing documents and commentary together | Available | |
| Voice (live) & dictation | Interviews, narration | Available | Tools and file creation may not run during live voice; switch to text to build |
| Connectors: SharePoint / OneDrive | Reading files from team sites | Unknown | Fetches on request; not a scheduled sync |
| Connectors: Outlook / Gmail | Finding emails and attachments (e.g., BU submissions) | Unknown | Often admin-gated; confirm before recommending |
| Connectors: Teams / Slack | Reading threads for context | Unknown | |
| Connectors: Google Drive | Files | Unknown | |
| Agent mode | Multi-step tasks across connected apps and the web | Unknown | Confirm data policy for finance data |
| Scheduled tasks | Recurring reminders and prompts | Unknown | Not a full replacement for an automation platform |
| Custom GPTs | Packaged assistants with instructions and knowledge | Unknown | Skills are usually preferable for procedures |
| Deep research | External research (benchmarks, regulations) | Unknown | Not for internal data |

## 2. Microsoft 365 / productivity

| Tool | Use for | Status |
|---|---|---|
| Excel (incl. Power Query, Power Pivot) | Repeatable data refresh, transformations, models | Available |
| Office Scripts / VBA macros | In-workbook automation | Unknown |
| PowerPoint with linked Excel objects | Refreshable decks | Available |
| SharePoint lists / Microsoft Lists | Trackers, mapping tables, submission status | Unknown |
| Forms | Structured input collection from contributors | Unknown |
| Teams | Notifications, approvals | Unknown |

## 3. Finance systems

| Tool | Use for | Status | Notes |
|---|---|---|---|
| ERP: _[SAP / Oracle / NetSuite / Dynamics / Workday]_ | Actuals, sub-ledgers, journals | Unknown | Ask about saved report variants and scheduled exports |
| EPM / planning: _[Adaptive / Anaplan / OneStream / Hyperion / Planful]_ | Budget, forecast, consolidation | Unknown | Ask about native reports and exports |
| Close / reconciliation: _[BlackLine / Trintech / FloQast]_ | Reconciliations, close checklist, matching | Unknown | |
| AP automation / OCR: _[Coupa / Basware / Tungsten]_ | Invoice capture | Unknown | |
| Expense: _[Concur / Expensify]_ | Expense data | Unknown | |
| BI: _[Power BI / Tableau]_ | Dashboards replacing static reports | Unknown | |

## 4. Automation & integration

| Tool | Use for | Status | Notes |
|---|---|---|---|
| Power Automate (cloud) | Unattended flows: save email attachments to SharePoint, scheduled triggers, approvals, notifications | Unknown | Usually needs IT or citizen-developer approval |
| Power Automate Desktop / RPA (_UiPath, Automation Anywhere_) | Screen-level automation of legacy systems | Unknown | IT-owned; higher effort |
| Scheduled scripts / servers (Python, Azure Functions) | Unattended data pipelines | Unknown | IT-owned |
| Local Python (user laptop) | Running scripts outside ChatGPT | Unknown | Check end-user computing (EUC) policy |

## 5. Data & analytics

| Tool | Use for | Status |
|---|---|---|
| Data warehouse / lake: _[Snowflake / Databricks / Synapse]_ | Central finance data | Unknown |
| Power BI dataflows | Shared, refreshable data prep | Unknown |

## 6. Internal tools

| Tool | Use for | Status | Contact |
|---|---|---|---|
| _[add]_ | | | |

---

## 7. Known capability limits

State these honestly when they affect a recommendation:
- **ChatGPT does not run unattended.** Skills run when a user invokes them. For "every WD+1 at 7am, save the attachments", use Power Automate or similar.
- **Connectors fetch on request.** A mail or SharePoint connector can find and read items when asked during a chat. It isn't a background sync, and admins may restrict it.
- **The sandbox can't reach internal systems.** Scripts in ChatGPT operate on uploaded or connector-fetched files. Live ERP queries need IT integration.
- **File size and session limits apply.** Very large extracts (millions of rows) may need pre-filtering in the source system or a proper data pipeline.
- **Voice mode limits.** During live voice, tools and file generation may not be available. Interview in voice, build in text.
- **Skill availability and sharing are admin-controlled.** Generated skills may need admin approval to be shared with a team or published to the workspace.
