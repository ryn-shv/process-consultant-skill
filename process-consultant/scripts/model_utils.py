"""Shared helpers for the process-consultant scripts: loading, validating and measuring a process model.

The process model format is documented in references/process-model.md.
"""
import json
import re
import sys

CATEGORIES = {
    # code: (label, fill, stroke)
    "ELIM": ("Eliminate", "#e5e7eb", "#6b7280"),
    "STD": ("Standardise / fix upstream", "#fef3c7", "#d97706"),
    "AI": ("Automate with AI", "#ede9fe", "#7c3aed"),
    "PY": ("Automate with script", "#dbeafe", "#2563eb"),
    "SYS": ("System / integration", "#cffafe", "#0891b2"),
    "AST": ("AI-assisted human", "#dcfce7", "#16a34a"),
    "MAN": ("Keep manual", "#fee2e2", "#dc2626"),
}
NEUTRAL = ("Not yet assessed", "#ffffff", "#475569")

MOVEMENT_WORDS = re.compile(
    r"\b(download|export|extract|copy|paste|re-?key|upload|email|e-mail|send|forward|save as|import)\w*",
    re.IGNORECASE,
)


class ModelError(Exception):
    pass


def load_model(path):
    try:
        with open(path, encoding="utf-8") as f:
            model = json.load(f)
    except json.JSONDecodeError as e:
        raise ModelError(f"{path} is not valid JSON: {e}")
    if "process" not in model or "steps" not in model:
        raise ModelError("Model needs top-level 'process' and 'steps'. See references/process-model.md.")
    return model


def edges_of(step):
    """Return [(target_id, label)] for a step's `next` field."""
    out = []
    for item in step.get("next", []) or []:
        if isinstance(item, str):
            out.append((item, ""))
        elif isinstance(item, dict) and "to" in item:
            out.append((item["to"], item.get("label", "")))
        else:
            raise ModelError(f"Step {step.get('id')}: cannot read next item {item!r}")
    return out


def get_view(model, view):
    """Return (steps, category_fn, minutes_fn) for 'current' or 'future'."""
    if view == "current":
        steps = model["steps"]
        cat = lambda s: (s.get("automation") or {}).get("category")
    elif view == "future":
        steps = model.get("future_steps") or []
        cat = lambda s: s.get("category")
    else:
        raise ModelError(f"Unknown view {view}")
    mins = lambda s: s.get("effort_minutes")
    return steps, cat, mins


def validate(steps, lanes, view_name="current"):
    """Raise ModelError for fatal problems; return (lanes, warnings)."""
    warnings = []
    if not steps:
        raise ModelError(f"No steps in the {view_name} view.")
    ids = [s.get("id") for s in steps]
    if any(i is None for i in ids):
        raise ModelError(f"Every step needs an 'id' ({view_name} view).")
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ModelError(f"Duplicate step ids in {view_name} view: {sorted(dupes)}")
    idset = set(ids)
    lanes = list(lanes or [])
    for s in steps:
        if "name" not in s:
            raise ModelError(f"Step {s['id']} has no 'name'.")
        for tgt, _ in edges_of(s):
            if tgt not in idset:
                raise ModelError(f"Step {s['id']} points to unknown step '{tgt}' ({view_name} view).")
        lane = s.get("lane") or "Unassigned"
        s.setdefault("lane", lane)
        if lane not in lanes:
            lanes.append(lane)
            warnings.append(f"Lane '{lane}' (step {s['id']}) was not in 'lanes'; added.")
        cat = (s.get("automation") or {}).get("category") if view_name == "current" else s.get("category")
        if cat and cat not in CATEGORIES:
            warnings.append(f"Step {s['id']}: unknown category '{cat}' (expected one of {list(CATEGORIES)}).")
        if s.get("evidence_status") and s["evidence_status"] not in ("confirmed", "contradicted", "discovered", "not_evidenced"):
            warnings.append(f"Step {s['id']}: unknown evidence_status '{s['evidence_status']}'.")
        if len(s["name"].split()) > 8:
            warnings.append(f"Step {s['id']}: name has more than 8 words - shorten it (details go in 'description').")
        for key in ("effort_minutes", "wait_hours", "data_movements"):
            v = s.get(key)
            if v is not None and (not isinstance(v, (int, float)) or v < 0):
                raise ModelError(f"Step {s['id']}: '{key}' must be a non-negative number.")
    # keep only lanes that are used, preserving order
    used = {s["lane"] for s in steps}
    lanes = [l for l in lanes if l in used]
    return lanes, warnings


def _tasks(steps):
    return [s for s in steps if s.get("type", "task") not in ("start", "end", "decision")]


def count_handoffs(steps):
    """Edges where work passes to a different lane. A decision counts once, however many branches leave it."""
    by_id = {s["id"]: s for s in steps}
    n = 0
    for s in steps:
        changes = [t for t, _ in edges_of(s) if t in by_id and by_id[t].get("lane") != s.get("lane")]
        if s.get("type") == "decision":
            n += 1 if changes else 0
        else:
            n += len(changes)
    return n


def count_movements(steps):
    """Manual data movements. Uses explicit `data_movements` counts when the model has them; otherwise a keyword
    heuristic over name/description/pain points (labelled as such)."""
    tasks = _tasks(steps)
    if any("data_movements" in s for s in tasks):
        return sum(int(s.get("data_movements") or 0) for s in tasks), "explicit"
    n = sum(
        1 for s in tasks
        if MOVEMENT_WORDS.search(" ".join([s.get("name", ""), s.get("description", "")] + list(s.get("pain_points") or [])))
    )
    return n, "heuristic (add data_movements per step for an exact count)"


def minutes_by_lane(steps, future_from_automation=False):
    out = {}
    for s in _tasks(steps):
        if future_from_automation:
            a = s.get("automation") or {}
            v = a.get("future_effort_minutes", s.get("effort_minutes"))
        else:
            v = s.get("effort_minutes")
        out[s.get("lane", "Unassigned")] = out.get(s.get("lane", "Unassigned"), 0) + (v or 0)
    return out


def metrics(model):
    """Headline metrics, computed deterministically from the model.

    Hands-on time = everyone's time on the process (all lanes), so that results are comparable across teams;
    the per-lane breakdown shows the process owner's own time separately.
    """
    p = model["process"]
    runs = p.get("runs_per_year") or 0
    steps = model["steps"]
    tasks = _tasks(steps)
    cur_min = sum(s.get("effort_minutes") or 0 for s in tasks)
    assessed = [s for s in tasks if (s.get("automation") or {}).get("category")]
    fut_min_steps = sum(
        (s.get("automation") or {}).get("future_effort_minutes", s.get("effort_minutes") or 0) or 0 for s in tasks
    )
    movements, movement_basis = count_movements(steps)
    m = {
        "process": p.get("name"),
        "runs_per_year": runs,
        "steps_current": len(tasks),
        "steps_assumed": sum(1 for s in steps if s.get("assumed")),
        "assumed_process_fields": p.get("assumed_fields", []),
        "hours_per_run_current": round(cur_min / 60, 2),
        "hours_per_year_current": round(cur_min * runs / 60, 1),
        "hours_per_run_by_lane_current": {k: round(v / 60, 2) for k, v in minutes_by_lane(steps).items()},
        "handoffs_current": count_handoffs(steps),
        "manual_data_movements_current": movements,
        "manual_data_movements_basis": movement_basis,
        "control_points_current": sum(1 for s in steps if s.get("is_control")),
        "steps_assessed": len(assessed),
        "elapsed_days_current": p.get("elapsed_days_current"),
    }
    if assessed:  # only once Stage 4 has run - avoids quoting "future = current" at Stage 3
        m["hours_per_run_future_step_estimates"] = round(fut_min_steps / 60, 2)
        m["hours_per_year_future_step_estimates"] = round(fut_min_steps * runs / 60, 1)
        m["hours_per_run_by_lane_future"] = {
            k: round(v / 60, 2) for k, v in minutes_by_lane(steps, future_from_automation=True).items()
        }
        m["elapsed_days_future"] = p.get("elapsed_days_future")
    fsteps = model.get("future_steps") or []
    fmin = 0
    if fsteps:
        ftasks = _tasks(fsteps)
        fmin = sum(s.get("effort_minutes") or 0 for s in ftasks)
        fmov, fbasis = count_movements(fsteps)
        m.update(
            {
                "steps_future": len(ftasks),
                "hours_per_run_future_design": round(fmin / 60, 2),
                "hours_per_year_future_design": round(fmin * runs / 60, 1),
                "hours_per_run_by_lane_future_design": {k: round(v / 60, 2) for k, v in minutes_by_lane(fsteps).items()},
                "handoffs_future": count_handoffs(fsteps),
                "manual_data_movements_future": fmov,
                "elapsed_days_future": p.get("elapsed_days_future"),
            }
        )
        if assessed and fut_min_steps and abs(fmin - fut_min_steps) / fut_min_steps > 0.10:
            m["warning"] = (
                f"Future-state design ({fmin} min/run) differs from step-level estimates "
                f"({fut_min_steps} min/run) by more than 10% - reconcile before reporting."
            )
    # Headline saving: future-state design if present, else step-level estimates; only once Stage 4 has run
    fut_basis_min = fmin if fsteps else fut_min_steps
    if cur_min and (assessed or fsteps):
        m["saving_basis"] = "future-state design" if fsteps else "step-level estimates"
        m["saving_pct"] = round(100 * (1 - fut_basis_min / cur_min), 1)
        m["hours_per_year_saved"] = round((cur_min - fut_basis_min) * runs / 60, 1)
    if p.get("hourly_cost") and "hours_per_year_saved" in m:
        m["value_per_year"] = round(m["hours_per_year_saved"] * p["hourly_cost"], 0)
        m["currency"] = p.get("currency", "")
    return m


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "process").lower()).strip("-")[:60] or "process"


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)
