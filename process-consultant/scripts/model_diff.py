#!/usr/bin/env python3
"""Compare a user-reviewed model with the previous version and list every change, comment and problem.

Use it whenever the user uploads a *_model_reviewed.json from the workflow editor (or any edited model).
The report tells you exactly what the user changed, which comments and answers need a response, and which
checks now fail - so you can rectify the model without guessing.

Usage:
  python model_diff.py previous_model.json reviewed_model.json [--out review_diff.md]
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_utils import ModelError, fail, load_model, metrics, validate  # noqa: E402

SKIP_FIELDS = {"review_comment"}


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def flatten(d, prefix=""):
    out = {}
    for k, v in (d or {}).items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


def as_items(lst):
    out = []
    for x in lst or []:
        out.append({"text": x, "status": "Open", "response": ""} if isinstance(x, str) else x)
    return out


def diff_steps(old, new, label, lines, actions):
    o = {s["id"]: s for s in old or []}
    n = {s["id"]: s for s in new or []}
    added = [i for i in n if i not in o]
    removed = [i for i in o if i not in n]
    if added:
        lines.append(f"**Added ({label}):** " + ", ".join(f"{i} \"{n[i].get('name', '')}\"" for i in added))
        for i in added:
            actions.append(f"New {label} step {i} \"{n[i].get('name', '')}\" - fill in missing details (time, inputs, systems) and confirm with the user if unclear.")
    if removed:
        lines.append(f"**Removed ({label}):** " + ", ".join(f"{i} \"{o[i].get('name', '')}\"" for i in removed))
        for i in removed:
            if o[i].get("is_control"):
                actions.append(f"{i} was a CONTROL point and was deleted - confirm with the user/control owner before accepting.")
    for i in n:
        if i not in o:
            continue
        fo, fn = flatten(o[i]), flatten(n[i])
        changes = [(k, fo.get(k), fn.get(k)) for k in sorted(set(fo) | set(fn)) if k not in SKIP_FIELDS and fo.get(k) != fn.get(k)]
        if changes:
            lines.append(f"- **{i} {n[i].get('name', '')}** ({label})")
            for k, a, b in changes:
                lines.append(f"  - `{k}`: {fmt(a)} → {fmt(b)}")
            keys = {k for k, _, _ in changes}
            if "assumed" in keys and not n[i].get("assumed"):
                lines.append("  - ✓ user confirmed this step")
            if keys & {"effort_minutes", "automation.future_effort_minutes"}:
                actions.append(f"{i}: time changed - savings, roadmap and report figures must be regenerated.")
            if "next" in keys:
                actions.append(f"{i}: flow changed - re-render maps; check the future state still covers it.")
            if o[i].get("is_control") and not n[i].get("is_control"):
                actions.append(f"{i}: control flag removed - confirm this is really not a control.")
        if n[i].get("review_comment"):
            actions.append(f"COMMENT on {i} \"{n[i].get('name', '')}\": {n[i]['review_comment']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("previous")
    ap.add_argument("reviewed")
    ap.add_argument("--out")
    args = ap.parse_args()
    try:
        old, new = load_model(args.previous), load_model(args.reviewed)
    except ModelError as e:
        fail(str(e))

    lines = [f"# Review of '{new['process'].get('name', '')}'", ""]
    actions = []
    rv = new.get("review") or {}
    if rv:
        lines.append(f"Reviewed by: {rv.get('reviewer') or '(not given)'} · at {rv.get('reviewed_at', '?')} · "
                     f"{len(rv.get('changelog') or [])} logged edit(s)")
        if rv.get("general_comments"):
            lines.append(f"\n**General comments:** {rv['general_comments']}")
            actions.append(f"GENERAL COMMENT: {rv['general_comments']}")
    lines.append("\n## Process-level changes")
    po, pn = flatten(old.get("process")), flatten(new.get("process"))
    pch = [(k, po.get(k), pn.get(k)) for k in sorted(set(po) | set(pn)) if po.get(k) != pn.get(k)]
    lines += [f"- `{k}`: {fmt(a)} → {fmt(b)}" for k, a, b in pch] or ["- none"]
    if old.get("lanes") != new.get("lanes"):
        lines.append(f"- lanes: {fmt(old.get('lanes'))} → {fmt(new.get('lanes'))}")

    lines.append("\n## Step changes")
    before = len(lines)
    diff_steps(old.get("steps"), new.get("steps"), "current", lines, actions)
    diff_steps(old.get("future_steps"), new.get("future_steps"), "future", lines, actions)
    if len(lines) == before:
        lines.append("- none")

    cur_ids = {s["id"] for s in new.get("steps") or []}
    for fs in new.get("future_steps") or []:
        gone = [r for r in fs.get("replaces") or [] if r not in cur_ids]
        if gone:
            actions.append(f"Future step {fs['id']} still lists removed current step(s) {', '.join(gone)} under 'replaces' - update the future state.")

    lines.append("\n## Assumptions & open questions")
    any_a = False
    for key in ("assumptions", "open_questions"):
        oi = {a["text"]: a for a in as_items(old.get(key))}
        for a in as_items(new.get(key)):
            prev = oi.get(a["text"])
            if prev is None or prev.get("status") != a.get("status") or prev.get("response") != a.get("response"):
                any_a = True
                lines.append(f"- [{a.get('status', 'Open')}] {a['text']}" + (f" → **{a['response']}**" if a.get("response") else ""))
                if a.get("status") in ("Corrected", "Rejected") or (a.get("response") and a.get("status") != "Confirmed"):
                    actions.append(f"ASSUMPTION {a.get('status')}: \"{a['text']}\" - user says: {a.get('response') or '(no detail)'}; update the model accordingly.")
        removed = [t for t in oi if t not in {a['text'] for a in as_items(new.get(key))}]
        for t in removed:
            any_a = True
            lines.append(f"- removed: {t}")
    if not any_a:
        lines.append("- no changes")

    lines.append("\n## Checks on the reviewed model")
    problems = []
    for view, key in (("current", "steps"), ("future", "future_steps")):
        if new.get(key):
            try:
                _, warns = validate(json.loads(json.dumps(new[key])), new.get("lanes"), view)
                problems += [f"WARNING: {w}" for w in warns]
            except ModelError as e:
                problems.append(f"ERROR: {e}")
                actions.insert(0, f"FIX FIRST - model error: {e}")
    lines += [f"- {p}" for p in problems] or ["- ✓ model is structurally valid"]

    try:
        mo, mn = metrics(old), metrics(new)
        lines.append("\n## Headline numbers (previous → reviewed)")
        for k in ("hours_per_run_current", "hours_per_year_current", "hours_per_year_saved", "saving_pct",
                  "handoffs_current", "steps_assumed"):
            if mo.get(k) != mn.get(k):
                lines.append(f"- {k}: {fmt(mo.get(k))} → {fmt(mn.get(k))}")
    except Exception as e:  # metrics are informative only
        lines.append(f"\n(metrics not computed: {e})")

    lines.append("\n## What to do next")
    lines += [f"{i}. {a}" for i, a in enumerate(actions, 1)] or ["1. No comments or corrections - regenerate outputs and confirm with the user."]
    lines.append(f"{max(len(actions), 1) + 1}. Re-run process_map.py and build_workbook.py, then tell the user what you changed and what you need from them.")
    report = "\n".join(lines) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
    print(report)


if __name__ == "__main__":
    main()
