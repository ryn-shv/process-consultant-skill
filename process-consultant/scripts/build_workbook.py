#!/usr/bin/env python3
"""Build the process-review Excel workbook (and opportunity-log CSV) from a process model.

Sheets: Summary · Steps (current state + recommendations, live ROI formulas) · Future State ·
        Build Plan · Roadmap · Assumptions & Questions · Opportunity Log

Usage:
  python build_workbook.py model.json --out outputs/
"""
import argparse
import csv
import os
import sys

sys.dont_write_bytecode = True  # keep the (possibly read-only) skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_utils import CATEGORIES, ModelError, fail, load_model, metrics, minutes_by_lane, slug, validate  # noqa: E402

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    fail("openpyxl is required: pip install openpyxl")

DARK = "1E293B"
HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor=DARK)
INPUT_FILL = PatternFill("solid", fgColor="FEF9C3")
THIN = Side(style="thin", color="E2E8F0")
BORDER = Border(bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
HORIZON_ORDER = {"Now": 0, "Next": 1, "Later": 2}
IMPACT_ORDER = {"High": 0, "Medium": 1, "Low": 2}
MAX_ROW = 500  # formula ranges


def fill_for(cat):
    if cat in CATEGORIES:
        return PatternFill("solid", fgColor=CATEGORIES[cat][1].lstrip("#"))
    return None


def header(ws, row, titles, widths=None):
    for i, t in enumerate(titles, 1):
        c = ws.cell(row=row, column=i, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=3)
    ws.auto_filter.ref = f"A{row}:{get_column_letter(len(titles))}{row}"


def join(v):
    if isinstance(v, list):
        return "; ".join(str(x) for x in v)
    return v if v is not None else ""


def build(model, out_dir):
    p = model["process"]
    lanes, warnings = validate(model["steps"], model.get("lanes"), "current")
    if model.get("future_steps"):
        _, w2 = validate(model["future_steps"], model.get("lanes"), "future")
        warnings += w2
    m = metrics(model)
    wb = Workbook()

    # ------------------------------------------------------------------ Steps sheet
    ws = wb.active
    ws.title = "Steps"
    cols = [
        ("ID", 7), ("Step", 30), ("Type", 9), ("Owner / lane", 16), ("Phase", 11), ("What it involves", 40),
        ("Inputs", 24), ("Outputs", 24), ("Systems", 16), ("Current min/run", 10), ("Wait hrs", 8),
        ("Pain points", 32), ("Control?", 9), ("Category", 9), ("Recommendation", 48), ("Tool", 24),
        ("Future min/run", 10), ("Saving min/run", 10), ("Hrs/yr saved", 10), ("Impact", 9), ("Build effort", 10),
        ("Confidence", 11), ("Horizon", 9), ("Dependencies", 28), ("Validation check", 30), ("Artefact / skill", 20),
        ("Assumed?", 9), ("Day / timing", 10), ("Data movements", 10), ("Enables / benefit note", 36),
        ("Evidence status", 12), ("Evidence from files", 48), ("Reviewer comment", 36),
    ]
    header(ws, 1, [c[0] for c in cols], [c[1] for c in cols])
    r = 2
    for s in model["steps"]:
        if s.get("type") in ("start", "end"):
            continue
        a = s.get("automation") or {}
        vals = [
            s["id"], s["name"], s.get("type", "task"), s.get("lane"), s.get("phase", ""), s.get("description", ""),
            join(s.get("inputs")), join(s.get("outputs")), join(s.get("systems")), s.get("effort_minutes"),
            s.get("wait_hours"), join(s.get("pain_points")), "Yes" if s.get("is_control") else "",
            a.get("category", ""), a.get("recommendation", ""), a.get("tool", ""), a.get("future_effort_minutes"),
            None, None, a.get("impact", ""), a.get("build_effort", ""), a.get("confidence", ""), a.get("horizon", ""),
            join(a.get("dependencies")), a.get("check", ""), a.get("artefact", ""), "Yes" if s.get("assumed") else "",
            s.get("day", ""), s.get("data_movements"), a.get("enables", ""),
            s.get("evidence_status", ""), "; ".join(f"{e.get('file', '')}: {e.get('finding', '')} [{e.get('status', '')}]" for e in s.get("evidence") or []),
            s.get("review_comment", ""),
        ]
        for ci, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=ci, value=v)
            c.alignment = WRAP
            c.border = BORDER
        ws.cell(row=r, column=18, value=f'=IF(OR(J{r}="",Q{r}=""),"",J{r}-Q{r})')
        ws.cell(row=r, column=19, value=f'=IF(R{r}="","",R{r}*Summary!$B$6/60)').number_format = "0.0"
        for col in (10, 17):
            ws.cell(row=r, column=col).fill = INPUT_FILL
        f = fill_for(a.get("category"))
        if f:
            ws.cell(row=r, column=14).fill = f
        r += 1
    last_step_row = r - 1

    # ------------------------------------------------------------------ Summary sheet
    sm = wb.create_sheet("Summary", 0)
    sm.column_dimensions["A"].width = 38
    sm.column_dimensions["B"].width = 22
    sm.column_dimensions["C"].width = 14
    sm.column_dimensions["D"].width = 16
    sm.column_dimensions["E"].width = 16
    sm["A1"] = p.get("name", "Process review")
    sm["A1"].font = Font(bold=True, size=16)
    sm["A2"] = f"{p.get('team', '')} · owner: {p.get('owner', '')} · {p.get('date', '')}".strip(" ·")
    sm["A2"].font = Font(color="475569")
    info = [
        ("Trigger", p.get("trigger")), ("Frequency", p.get("frequency")), ("Runs per year (input)", p.get("runs_per_year")),
        ("Deadline", p.get("deadline")), ("Final output", p.get("final_output")),
        ("Consumers", join(p.get("consumers"))), ("Loaded hourly cost (optional input)", p.get("hourly_cost")),
    ]
    rows = {}
    for i, (k, v) in enumerate(info, 4):
        sm.cell(row=i, column=1, value=k).font = Font(bold=True)
        sm.cell(row=i, column=2, value=v).alignment = WRAP
        rows[k] = i
    # keep runs per year at B6 (formulas reference Summary!$B$6)
    assert rows["Runs per year (input)"] == 6
    sm["B6"].fill = INPUT_FILL
    sm["B10"].fill = INPUT_FILL
    # whole-column ranges (to MAX_ROW) so steps added later by the user are included in every total
    rng = lambda col: f"Steps!${col}$2:${col}${MAX_ROW}"

    start = 13
    sm.cell(row=start, column=1, value="Headline metrics").font = Font(bold=True, size=13)
    for ci, t in enumerate(["Metric", "Current", "Future", "Change"], 1):
        c = sm.cell(row=start + 1, column=ci if ci == 1 else ci, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    R = start + 2
    sm.cell(row=R, column=1, value="Hands-on hours per run")
    sm.cell(row=R, column=2, value=f"=SUM({rng('J')})/60")
    sm.cell(row=R, column=3, value=f"=(SUM({rng('J')})-SUM({rng('R')}))/60")
    sm.cell(row=R, column=4, value=f"=IF(B{R}=0,\"\",C{R}/B{R}-1)").number_format = "0%"
    sm.cell(row=R + 1, column=1, value="Hours per year")
    sm.cell(row=R + 1, column=2, value=f"=B{R}*$B$6")
    sm.cell(row=R + 1, column=3, value=f"=C{R}*$B$6")
    sm.cell(row=R + 1, column=4, value=f"=C{R + 1}-B{R + 1}")
    sm.cell(row=R + 2, column=1, value="Hours saved per year (step estimates)")
    sm.cell(row=R + 2, column=2, value=f"=SUM({rng('S')})")
    sm.cell(row=R + 3, column=1, value="Value per year (hours saved × hourly cost)")
    sm.cell(row=R + 3, column=2, value=f'=IF($B$10="","n/a - add hourly cost",B{R + 2}*$B$10)')
    sm.cell(row=R + 4, column=1, value="Elapsed working days")
    sm.cell(row=R + 4, column=2, value=p.get("elapsed_days_current"))
    sm.cell(row=R + 4, column=3, value=p.get("elapsed_days_future"))
    sm.cell(row=R + 5, column=1, value="Steps")
    sm.cell(row=R + 5, column=2, value=m["steps_current"])
    sm.cell(row=R + 5, column=3, value=m.get("steps_future"))
    sm.cell(row=R + 6, column=1, value="Handoffs between people/teams")
    sm.cell(row=R + 6, column=2, value=m["handoffs_current"])
    sm.cell(row=R + 6, column=3, value=m.get("handoffs_future"))
    sm.cell(row=R + 7, column=1, value="Manual data movements (download/copy/email…)")
    sm.cell(row=R + 7, column=2, value=m["manual_data_movements_current"])
    sm.cell(row=R + 8, column=1, value="Control points")
    sm.cell(row=R + 8, column=2, value=m["control_points_current"])
    if model.get("future_steps"):
        sm.cell(row=R + 9, column=1, value="Hours per run - future-state design")
        sm.cell(row=R + 9, column=3, value="=SUM('Future State'!H2:H500)/60")
    for rr in range(R, R + 10):
        for cc in (2, 3, 4):
            cell = sm.cell(row=rr, column=cc)
            if cell.number_format == "General":
                cell.number_format = "#,##0.0"
    if m.get("warning"):
        sm.cell(row=R + 10, column=1, value=f"⚠ {m['warning']}").font = Font(color="B91C1C")

    cs = R + 12
    sm.cell(row=cs, column=1, value="By category").font = Font(bold=True, size=13)
    for ci, t in enumerate(["Category", "Steps", "Current min/run", "Hrs/yr saved"], 1):
        c = sm.cell(row=cs + 1, column=ci, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for k, (code, (label, _, _)) in enumerate(CATEGORIES.items()):
        rr = cs + 2 + k
        c = sm.cell(row=rr, column=1, value=f"{code} · {label}")
        c.fill = fill_for(code)
        sm.cell(row=rr, column=2, value=f'=COUNTIF({rng("N")},"{code}")')
        sm.cell(row=rr, column=3, value=f'=SUMIF({rng("N")},"{code}",{rng("J")})')
        sm.cell(row=rr, column=4, value=f'=SUMIF({rng("N")},"{code}",{rng("S")})').number_format = "#,##0.0"

    hs = cs + 2 + len(CATEGORIES) + 1
    sm.cell(row=hs, column=1, value="By horizon").font = Font(bold=True, size=13)
    for ci, t in enumerate(["Horizon", "Steps", "Hrs/yr saved"], 1):
        c = sm.cell(row=hs + 1, column=ci, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for k, h in enumerate(["Now", "Next", "Later"]):
        rr = hs + 2 + k
        sm.cell(row=rr, column=1, value=h)
        sm.cell(row=rr, column=2, value=f'=COUNTIF({rng("W")},"{h}")')
        sm.cell(row=rr, column=3, value=f'=SUMIF({rng("W")},"{h}",{rng("S")})').number_format = "#,##0.0"
    ls = hs + 6
    sm.cell(row=ls, column=1, value="By person / team (hands-on hrs per run)").font = Font(bold=True, size=13)
    for ci, t in enumerate(["Lane", "Current", "Future (step est.)", "Saved hrs/yr"], 1):
        c = sm.cell(row=ls + 1, column=ci, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    for k, lane in enumerate(lanes):
        rr = ls + 2 + k
        sm.cell(row=rr, column=1, value=lane)
        sm.cell(row=rr, column=2, value=f'=SUMIF({rng("D")},A{rr},{rng("J")})/60').number_format = "#,##0.0"
        sm.cell(row=rr, column=3, value=f'=B{rr}-SUMIF({rng("D")},A{rr},{rng("R")})/60').number_format = "#,##0.0"
        sm.cell(row=rr, column=4, value=f'=SUMIF({rng("D")},A{rr},{rng("S")})').number_format = "#,##0.0"
    note_row = ls + 3 + len(lanes)
    sm.cell(row=note_row, column=1, value="Yellow cells are inputs - change them and the workbook recalculates. "
            "Hands-on time includes everyone's time on the process; see 'By person / team' for each lane.").font = Font(italic=True, color="64748B")

    # Static snapshot: plain values (no formulas) so viewers that don't recalculate - and the assistant - can read them
    sm.column_dimensions["G"].width = 44
    sm.column_dimensions["H"].width = 16
    sm.cell(row=start, column=7, value="Snapshot at generation (values)").font = Font(bold=True, size=13)
    for ci, t in enumerate(["Metric", "Value"], 7):
        c = sm.cell(row=start + 1, column=ci, value=t)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
    snap = [
        ("Hands-on hrs/run - current", m.get("hours_per_run_current")),
        ("Hrs/yr - current", m.get("hours_per_year_current")),
        ("Hrs/run - future (step estimates)", m.get("hours_per_run_future_step_estimates")),
        ("Hrs/run - future (future-state design)", m.get("hours_per_run_future_design")),
        ("Hrs/yr saved (headline)", m.get("hours_per_year_saved")),
        ("Saving % (headline)", m.get("saving_pct")),
        ("Headline basis", m.get("saving_basis")),
        ("Handoffs current → future", f"{m.get('handoffs_current')} → {m.get('handoffs_future', 'n/a')}"),
        ("Manual data movements current → future",
         f"{m.get('manual_data_movements_current')} → {m.get('manual_data_movements_future', 'n/a')} ({m.get('manual_data_movements_basis')})"),
        ("Elapsed working days current → future", f"{m.get('elapsed_days_current')} → {m.get('elapsed_days_future')}"),
        ("Assumed steps / process fields", f"{m.get('steps_assumed')} / {', '.join(m.get('assumed_process_fields') or []) or 'none'}"),
    ]
    for k, (lbl, val) in enumerate(snap):
        sm.cell(row=start + 2 + k, column=7, value=lbl)
        sm.cell(row=start + 2 + k, column=8, value=val).alignment = WRAP

    # ------------------------------------------------------------------ Future State
    if model.get("future_steps"):
        fs = wb.create_sheet("Future State")
        fcols = [("ID", 7), ("Step", 32), ("Type", 9), ("Owner / lane", 16), ("Category", 9), ("What happens", 50),
                 ("Replaces", 18), ("Min/run", 9), ("Artefact / skill", 24), ("Control?", 9)]
        header(fs, 1, [c[0] for c in fcols], [c[1] for c in fcols])
        r = 2
        for s in model["future_steps"]:
            if s.get("type") in ("start", "end"):
                continue
            vals = [s["id"], s["name"], s.get("type", "task"), s.get("lane"), s.get("category", ""),
                    s.get("description", ""), join(s.get("replaces")), s.get("effort_minutes"), s.get("artefact", ""),
                    "Yes" if s.get("is_control") else ""]
            for ci, v in enumerate(vals, 1):
                c = fs.cell(row=r, column=ci, value=v)
                c.alignment, c.border = WRAP, BORDER
            f = fill_for(s.get("category"))
            if f:
                fs.cell(row=r, column=5).fill = f
            r += 1

    # ------------------------------------------------------------------ Build Plan (grouped by artefact)
    bp = wb.create_sheet("Build Plan")
    bcols = [("Artefact / skill", 26), ("Steps covered", 22), ("Categories", 14), ("Horizon(s)", 12),
             ("Build effort (max)", 12), ("Dependencies (horizon)", 40), ("Hrs/yr saved", 12), ("Hrs/yr saved (value at generation)", 14)]
    header(bp, 1, [c[0] for c in bcols], [c[1] for c in bcols])
    groups = {}
    for s in model["steps"]:
        a = s.get("automation") or {}
        art = a.get("artefact")
        if not art:
            continue
        if a.get("category") in ("MAN", "ELIM"):
            continue  # an artefact can support a manual step, but it doesn't automate it
        g = groups.setdefault(art, {"steps": [], "cats": set(), "hz": set(), "eff": [], "deps": set(), "mins": 0})
        g["steps"].append(s["id"])
        if a.get("category"):
            g["cats"].add(a["category"])
        if a.get("horizon"):
            g["hz"].add(a["horizon"])
        if a.get("build_effort"):
            g["eff"].append(a["build_effort"])
        g["deps"].update(f"{d} ({a.get('horizon', '?')})" for d in (a.get("dependencies") or []))
        if s.get("effort_minutes") is not None and a.get("future_effort_minutes") is not None:
            g["mins"] += s["effort_minutes"] - a["future_effort_minutes"]
    eff_rank = {"Low": 0, "Medium": 1, "High": 2}
    r = 2
    for art, g in sorted(groups.items(), key=lambda kv: min(HORIZON_ORDER.get(h, 9) for h in kv[1]["hz"] or ["x"])):
        vals = [art, ", ".join(g["steps"]), ", ".join(sorted(g["cats"])),
                ", ".join(sorted(g["hz"], key=lambda h: HORIZON_ORDER.get(h, 9))),
                max(g["eff"], key=lambda e: eff_rank.get(e, 0)) if g["eff"] else "", "; ".join(sorted(g["deps"]))]
        for ci, v in enumerate(vals, 1):
            c = bp.cell(row=r, column=ci, value=v)
            c.alignment, c.border = WRAP, BORDER
        bp.cell(row=r, column=7, value=f'=SUMIFS({rng("S")},{rng("Z")},A{r},{rng("N")},"<>MAN")').number_format = "#,##0.0"
        bp.cell(row=r, column=8, value=round(g["mins"] * (p.get("runs_per_year") or 0) / 60, 1))
        r += 1

    # ------------------------------------------------------------------ Roadmap
    rm = wb.create_sheet("Roadmap")
    rcols = [("Horizon", 9), ("Step ID", 8), ("Step", 30), ("Category", 9), ("Recommendation", 50), ("Artefact / skill", 22),
             ("Dependencies", 30), ("Impact", 9), ("Build effort", 10), ("Hrs/yr saved", 11), ("Owner", 16), ("Status", 12)]
    header(rm, 1, [c[0] for c in rcols], [c[1] for c in rcols])
    items = [s for s in model["steps"] if (s.get("automation") or {}).get("category") not in (None, "", "MAN")]
    items.sort(key=lambda s: (HORIZON_ORDER.get(s["automation"].get("horizon"), 9),
                              IMPACT_ORDER.get(s["automation"].get("impact"), 9)))
    r = 2
    for s in items:
        a = s["automation"]
        vals = [a.get("horizon", ""), s["id"], s["name"], a.get("category"), a.get("recommendation", ""),
                a.get("artefact", ""), join(a.get("dependencies")), a.get("impact", ""), a.get("build_effort", ""),
                None, "", "Not started"]
        for ci, v in enumerate(vals, 1):
            c = rm.cell(row=r, column=ci, value=v)
            c.alignment, c.border = WRAP, BORDER
        rm.cell(row=r, column=10, value=f'=IFERROR(INDEX({rng("S")},MATCH(B{r},{rng("A")},0)),"")').number_format = "#,##0.0"
        f = fill_for(a.get("category"))
        if f:
            rm.cell(row=r, column=4).fill = f
        r += 1

    # ------------------------------------------------------------------ Assumptions & Questions
    aq = wb.create_sheet("Assumptions & Questions")
    header(aq, 1, ["Type", "Item", "Status", "User response"], [14, 70, 12, 50])
    r = 2
    for kind, key in (("Assumption", "assumptions"), ("Open question", "open_questions")):
        for item in model.get(key, []) or []:
            if isinstance(item, dict):  # from the workflow editor: {text, status, response}
                vals = [kind, item.get("text", ""), item.get("status", "Open"), item.get("response", "")]
            else:
                vals = [kind, item, "Open", ""]
            for ci, v in enumerate(vals, 1):
                c = aq.cell(row=r, column=ci, value=v)
                c.alignment, c.border = WRAP, BORDER
            r += 1
    for s in model["steps"]:
        if s.get("assumed"):
            aq.cell(row=r, column=1, value="Assumed step")
            aq.cell(row=r, column=2, value=f"{s['id']} {s['name']} - figures or existence assumed, please confirm").alignment = WRAP
            r += 1

    # ------------------------------------------------------------------ Files & Evidence
    if model.get("files"):
        fe = wb.create_sheet("Files & Evidence")
        header(fe, 1, ["File", "Role", "Used in steps", "Summary", "Signals"], [30, 12, 16, 50, 70])
        for i, f in enumerate(model["files"], 2):
            for ci, v in enumerate([f.get("name", ""), f.get("role", ""), join(f.get("step_ids")), f.get("summary", ""), join(f.get("signals"))], 1):
                c = fe.cell(row=i, column=ci, value=v)
                c.alignment, c.border = WRAP, BORDER

    # ------------------------------------------------------------------ Opportunity Log (static values for central backlog)
    ol = wb.create_sheet("Opportunity Log")
    ocols = ["date", "function", "team", "process", "process_owner", "step_id", "step_name", "category",
             "recommendation", "tool", "horizon", "current_hrs_yr", "future_hrs_yr", "hrs_saved_yr", "build_effort",
             "confidence", "dependencies", "status"]
    header(ol, 1, ocols, [11, 10, 10, 28, 18, 8, 28, 9, 48, 22, 9, 10, 10, 10, 10, 10, 30, 11])
    runs = p.get("runs_per_year") or 0
    log_rows = []
    for s in model["steps"]:
        a = s.get("automation") or {}
        if not a.get("category"):
            continue
        if a.get("category") == "MAN" and (a.get("future_effort_minutes") is None or a["future_effort_minutes"] >= (s.get("effort_minutes") or 0)):
            continue  # unchanged manual steps aren't opportunities
        cur = (s.get("effort_minutes") or 0) * runs / 60
        fut = (a.get("future_effort_minutes") if a.get("future_effort_minutes") is not None else (s.get("effort_minutes") or 0)) * runs / 60
        log_rows.append([
            p.get("date", ""), p.get("function", "Finance"), p.get("team", ""), p.get("name", ""), p.get("owner", ""),
            s["id"], s["name"], a.get("category"), a.get("recommendation", ""), a.get("tool", ""), a.get("horizon", ""),
            round(cur, 1), round(fut, 1), round(cur - fut, 1), a.get("build_effort", ""), a.get("confidence", ""),
            join(a.get("dependencies")), "Proposed",
        ])
    for i, row in enumerate(log_rows, 2):
        for ci, v in enumerate(row, 1):
            c = ol.cell(row=i, column=ci, value=v)
            c.alignment, c.border = WRAP, BORDER

    os.makedirs(out_dir, exist_ok=True)
    base = slug(p.get("name"))
    xlsx = os.path.join(out_dir, f"{base}_process_review.xlsx")
    wb.save(xlsx)
    csv_path = os.path.join(out_dir, f"{base}_opportunity_log.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(ocols)
        w.writerows(log_rows)
    return xlsx, csv_path, warnings, m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()
    try:
        model = load_model(args.model)
        xlsx, csv_path, warnings, m = build(model, args.out)
    except ModelError as e:
        fail(str(e))
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    print(f"Wrote:\n  {xlsx}\n  {csv_path}")
    if "hours_per_year_saved" in m:
        print(f"Current: {m['hours_per_year_current']} hrs/yr · saving ≈ {m['hours_per_year_saved']} hrs/yr "
              f"({m['saving_pct']}%, basis: {m['saving_basis']})")
    else:
        print(f"Current: {m['hours_per_year_current']} hrs/yr · no automation assessed yet")


if __name__ == "__main__":
    main()
