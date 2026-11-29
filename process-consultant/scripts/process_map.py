#!/usr/bin/env python3
"""Render a process model as swimlane flowcharts.

Outputs for each view (current / future):
  <slug>_<view>.png             - swimlane map only (readable inline in chat), coloured by automation category
  <slug>_<view>_with_notes.png  - the map plus the step-notes table ("side notes") underneath: the full deliverable
  <slug>_<view>_with_notes.svg  - same, vector
  <slug>_<view>.mmd             - Mermaid code (paste into Mermaid Live, Confluence, Notion, etc.)
  <slug>_<view>.drawio          - editable diagram for diagrams.net (can export to Visio)
  <slug>_metrics.json           - headline metrics computed from the model: quote numbers from here

Usage:
  python process_map.py model.json --out outputs/ [--view current|future|both] [--as-is] [--no-notes]
                        [--formats png,svg,mmd,drawio]
  --as-is   Stage-3 view (no automation colours) even after Stage 4 has added recommendations; files get an _asis suffix.
"""
import argparse
import json
import os
import sys
import textwrap
from collections import defaultdict, deque
from xml.sax.saxutils import escape, quoteattr

sys.dont_write_bytecode = True  # keep the (possibly read-only) skill folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_utils import CATEGORIES, NEUTRAL, ModelError, edges_of, fail, get_view, load_model, metrics, slug, validate  # noqa: E402

# Layout constants (inches)
BOX_W, BOX_H = 1.45, 0.78
COL_W = 1.95
SLOT_H = 1.05
LANE_PAD = 0.18
LABEL_W = 1.25
MARGIN = 0.3
TITLE_H = 1.05
LEGEND_H = 0.45


# ----------------------------------------------------------------------------- layout
def compute_layout(steps, lanes):
    ids = [s["id"] for s in steps]
    by_id = {s["id"]: s for s in steps}
    out = {i: edges_of(by_id[i]) for i in ids}
    incoming = defaultdict(int)
    for i in ids:
        for t, _ in out[i]:
            incoming[t] += 1
    starts = [i for i in ids if by_id[i].get("type") == "start"] or [i for i in ids if incoming[i] == 0] or [ids[0]]

    # DFS to find back edges (rework loops) so the layering is acyclic
    color = {i: 0 for i in ids}
    back = set()
    order = starts + [i for i in ids if i not in starts]
    for root in order:
        if color[root]:
            continue
        stack = [(root, iter(out[root]))]
        color[root] = 1
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                color[node] = 2
                stack.pop()
                continue
            t = nxt[0]
            if color[t] == 1:
                back.add((node, t))
            elif color[t] == 0:
                color[t] = 1
                stack.append((t, iter(out[t])))

    # Longest-path layering over forward edges
    fwd = {i: [t for t, _ in out[i] if (i, t) not in back] for i in ids}
    indeg = defaultdict(int)
    for i in ids:
        for t in fwd[i]:
            indeg[t] += 1
    rank = {i: 0 for i in ids}
    q = deque([i for i in ids if indeg[i] == 0])
    while q:
        n = q.popleft()
        for t in fwd[n]:
            rank[t] = max(rank[t], rank[n] + 1)
            indeg[t] -= 1
            if indeg[t] == 0:
                q.append(t)

    # Pull non-start sources (steps nothing points to, e.g. a parallel extract) right, next to their successor
    for i in ids:
        if incoming[i] == 0 and by_id[i].get("type") != "start" and fwd[i]:
            rank[i] = max(rank[i], min(rank[t] for t in fwd[i]) - 1)

    # Rework steps (every exit loops back, e.g. "make review changes") sit in the same column as the decision
    # that sends work to them, so the loop doesn't cut across the next step on the main path.
    preds = defaultdict(list)
    for i in ids:
        for t in fwd[i]:
            preds[t].append(i)
    rework = set()
    for i in ids:
        if not fwd[i] and any((i, t) in back for t, _ in out[i]) and len(preds[i]) == 1:
            rank[i] = rank[preds[i][0]]
            rework.add(i)

    # Slots inside (lane, rank) cells; rework steps go below the main-path step
    cell = defaultdict(list)
    for i in sorted(ids, key=lambda i: (i in rework, ids.index(i))):
        cell[(by_id[i]["lane"], rank[i])].append(i)
    lane_slots = {l: max([len(v) for (ln, _), v in cell.items() if ln == l] or [1]) for l in lanes}
    lane_top, y = {}, 0.0
    for l in lanes:
        lane_top[l] = y
        y += lane_slots[l] * SLOT_H + 2 * LANE_PAD
    total_h = y
    pos = {}
    for (l, r), members in cell.items():
        n = len(members)
        block = lane_slots[l] * SLOT_H
        start = lane_top[l] + LANE_PAD + (block - n * SLOT_H) / 2
        for k, i in enumerate(members):
            pos[i] = (LABEL_W + MARGIN + r * COL_W + BOX_W / 2, start + k * SLOT_H + SLOT_H / 2)
    ncols = max(rank.values()) + 1
    return {
        "pos": pos,
        "rank": rank,
        "back": back,
        "lane_top": lane_top,
        "lane_h": {l: lane_slots[l] * SLOT_H + 2 * LANE_PAD for l in lanes},
        "height": total_h,
        "width": LABEL_W + MARGIN * 2 + ncols * COL_W,
        "out": out,
    }


# ----------------------------------------------------------------------------- notes table rows
def is_assessed(steps):
    return any((s.get("automation") or {}).get("category") for s in steps)


def note_rows(steps, view, cat_of):
    rows = []
    if view == "current" and not is_assessed(steps):
        # Stage 3 (as-is) notes: what each step involves, for the user to validate
        for s in steps:
            if s.get("type") in ("start", "end"):
                continue
            io = " -> ".join(x for x in ["; ".join(s.get("inputs") or []), "; ".join(s.get("outputs") or [])] if x)
            mins = f"{s['effort_minutes']}m" if s.get("effort_minutes") is not None else ""
            if s.get("wait_hours"):
                mins += f" (+{s['wait_hours']}h wait)"
            desc = s.get("description", "")
            if s.get("is_control"):
                desc = f"[CONTROL: {s.get('control_note', 'review/approval')}] " + desc
            rows.append([s["id"], ("[ASSUMED] " if s.get("assumed") else "") + s["name"], s.get("lane", ""), desc, io, "; ".join(s.get("systems") or []), mins,
                         "; ".join(s.get("pain_points") or [])])
        header = ["ID", "Step", "Owner", "What it involves", "Inputs -> outputs", "Systems", "Time", "Pain points"]
        fracs = [0.04, 0.15, 0.1, 0.25, 0.17, 0.09, 0.06, 0.14]
        return header, fracs, rows
    for s in steps:
        if s.get("type") in ("start", "end"):
            continue
        a = s.get("automation") or {}
        c = cat_of(s) or ""
        if view == "current":
            today = f"{s['effort_minutes']}m" if s.get("effort_minutes") is not None else ""
            after = f"{a['future_effort_minutes']}m" if a.get("future_effort_minutes") is not None else ""
            rec = a.get("recommendation", "")
            if a.get("check"):
                rec += f"  [Check: {a['check']}]"
            rows.append([s["id"], ("[ASSUMED] " if s.get("assumed") else "") + s["name"], today, c, rec, a.get("tool", ""), after, a.get("horizon", "")])
        else:
            rows.append(
                [
                    s["id"],
                    s["name"],
                    c,
                    s.get("description", ""),
                    ", ".join(s.get("replaces", []) or []),
                    s.get("artefact", ""),
                    f"{s['effort_minutes']}m" if s.get("effort_minutes") is not None else "",
                ]
            )
    if view == "current":
        header = ["ID", "Step", "Today", "Cat.", "Recommendation (side note)", "Tool", "After", "When"]
        fracs = [0.04, 0.15, 0.05, 0.05, 0.42, 0.17, 0.05, 0.07]
    else:
        header = ["ID", "Step", "Cat.", "What happens", "Replaces", "Skill / tool", "Min"]
        fracs = [0.05, 0.2, 0.06, 0.37, 0.12, 0.15, 0.05]
    return header, fracs, rows


# ----------------------------------------------------------------------------- PNG / SVG
def render_image(model, view, steps, lanes, lay, cat_of, out_base, formats, notes=True):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

    by_id = {s["id"]: s for s in steps}
    W = lay["width"]
    map_h = lay["height"]
    header, fracs, rows = note_rows(steps, view, cat_of)

    # notes height
    font_notes = 8
    char_in = font_notes * 0.52 / 72  # approximate average char width in inches
    line_in = font_notes * 1.45 / 72
    table_w = W - 2 * MARGIN
    wrapped_rows, row_h = [], []
    if notes and rows:
        for r in [header] + rows:
            cells = []
            for txt, f in zip(r, fracs):
                width_chars = max(4, int(table_w * f / char_in) - 1)
                cells.append(textwrap.wrap(str(txt), width_chars) or [""])
            wrapped_rows.append(cells)
            row_h.append(max(len(c) for c in cells) * line_in + 0.08)
    notes_h = (sum(row_h) + 0.45) if wrapped_rows else 0

    H = TITLE_H + LEGEND_H + map_h + notes_h + MARGIN
    dpi = max(90, min(200, int(4200 / W)))
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    # Title
    p = model["process"]
    m = metrics(model)
    if view == "current":
        view_label = "Current state - opportunity map" if is_assessed(steps) else "Current state - as-is map (please validate)"
    else:
        view_label = "Future state - optimised workflow"
    ax.text(MARGIN, 0.38, p.get("name", "Process"), fontsize=17, fontweight="bold", color="#0f172a", va="center")
    ax.text(MARGIN, 0.72, view_label, fontsize=11, color="#475569", va="center")
    if view == "current":
        summ = (
            f"{m['steps_current']} steps · {m['hours_per_run_current']} hrs/run · "
            f"{m['hours_per_year_current']} hrs/yr · {m['handoffs_current']} handoffs · "
            f"{m['control_points_current']} control points"
        )
        if m.get("elapsed_days_current") is not None:
            summ += f" · {m['elapsed_days_current']} working days"
    else:
        summ = (
            f"{m.get('steps_future', '?')} steps · {m.get('hours_per_run_future_design', '?')} hrs/run · "
            f"{m.get('hours_per_year_future_design', '?')} hrs/yr · saving {m.get('saving_pct', '?')}%"
        )
        if m.get("elapsed_days_future") is not None:
            summ += f" · {m.get('elapsed_days_current', '?')} → {m['elapsed_days_future']} working days"
    ax.text(W - MARGIN, 0.42, summ, fontsize=10, color="#334155", va="center", ha="right")
    n_assumed = sum(1 for s in steps if s.get("assumed")) + len(p.get("assumed_fields") or [])
    if n_assumed:
        ax.text(W - MARGIN, 0.74, f"{n_assumed} item(s) are assumptions - marked \"ASSUMED\" - please confirm",
                fontsize=9, color="#b45309", va="center", ha="right", style="italic")

    # Legend
    used = []
    for s in steps:
        c = cat_of(s)
        if c in CATEGORIES and c not in used:
            used.append(c)
    order = [c for c in CATEGORIES if c in used]
    lx, ly = MARGIN, TITLE_H + 0.12
    for c in order:
        label, fill, stroke = CATEGORIES[c]
        ax.add_patch(Rectangle((lx, ly), 0.28, 0.2, facecolor=fill, edgecolor=stroke, lw=1.2))
        ax.text(lx + 0.36, ly + 0.1, f"{c} · {label}", fontsize=8.5, va="center", color="#334155")
        lx += 0.5 + len(label) * 0.075 + 0.45
    ax.text(lx + 0.1, ly + 0.1, "◆ = control point   dashed arrow = rework loop   ASSUMED = not yet confirmed", fontsize=8.5, va="center", color="#64748b")

    oy = TITLE_H + LEGEND_H  # map origin y

    # Lanes
    for k, l in enumerate(lanes):
        top = oy + lay["lane_top"][l]
        h = lay["lane_h"][l]
        ax.add_patch(
            Rectangle((MARGIN, top), W - 2 * MARGIN, h, facecolor="#f8fafc" if k % 2 == 0 else "#f1f5f9", edgecolor="#cbd5e1", lw=0.8)
        )
        ax.add_patch(Rectangle((MARGIN, top), LABEL_W - 0.05, h, facecolor="#e2e8f0", edgecolor="#cbd5e1", lw=0.8))
        ax.text(
            MARGIN + (LABEL_W - 0.05) / 2, top + h / 2, "\n".join(textwrap.wrap(l, 14)),
            fontsize=9.5, fontweight="bold", color="#1e293b", ha="center", va="center",
        )

    # Nodes
    patches = {}
    for s in steps:
        x, y = lay["pos"][s["id"]]
        y += oy
        c = cat_of(s)
        _, fill, stroke = CATEGORIES.get(c, NEUTRAL)
        t = s.get("type", "task")
        if t == "decision":
            dw, dh = BOX_W * 0.95, BOX_H * 1.05
            patch = Polygon([(x, y - dh / 2), (x + dw / 2, y), (x, y + dh / 2), (x - dw / 2, y)], closed=True,
                            facecolor=fill if c else "#fffbeb", edgecolor=stroke if c else "#b45309", lw=1.4)
            label = "\n".join(textwrap.wrap(s["name"], 16))
            fs = 7.3
        elif t in ("start", "end"):
            patch = Ellipse((x, y), BOX_W, BOX_H * 0.75, facecolor="#0f172a", edgecolor="#0f172a")
            label = "\n".join(textwrap.wrap(s["name"], 18))
            fs = 7.8
        else:
            patch = FancyBboxPatch((x - BOX_W / 2, y - BOX_H / 2), BOX_W, BOX_H, boxstyle="round,pad=0,rounding_size=0.08",
                                   facecolor=fill, edgecolor=stroke, lw=1.6 if c else 1.0,
                                   linestyle="--" if c == "ELIM" or t == "wait" else "-")
            wrapped = textwrap.wrap(s["name"], 19)
            if len(wrapped) > 3:
                wrapped = wrapped[:3]
                wrapped[2] = wrapped[2][:17] + "…"
                print(f"WARNING: step {s['id']} name is too long for the map and was shortened - keep names to 8 words or fewer.", file=sys.stderr)
            label = "\n".join(wrapped)
            fs = 7.8
        if s.get("assumed"):
            patch.set_linestyle(":")
            patch.set_linewidth(2.0)
        patch.set_zorder(3)
        ax.add_patch(patch)
        patches[s["id"]] = patch
        txt_color = "white" if t in ("start", "end") else "#0f172a"
        ax.text(x, y + (0.02 if t != "task" else 0.03), label, fontsize=fs, ha="center", va="center", color=txt_color, zorder=4)
        if s.get("assumed"):
            ax.text(x, y - (BOX_H / 2 if t != "decision" else BOX_H * 0.55) - 0.02, "ASSUMED", fontsize=6.3, fontweight="bold",
                    color="#b45309", ha="center", va="bottom", zorder=4,
                    bbox=dict(boxstyle="round,pad=0.12", fc="#fffbeb", ec="#f59e0b", lw=0.6))
        if t == "task":
            ax.text(x - BOX_W / 2 + 0.06, y - BOX_H / 2 + 0.1, s["id"], fontsize=6.8, fontweight="bold", color=stroke if c else "#475569", va="center", zorder=4)
            if c:
                ax.text(x + BOX_W / 2 - 0.06, y - BOX_H / 2 + 0.1, c, fontsize=6.5, fontweight="bold", color=stroke, ha="right", va="center", zorder=4)
            bits = [s["day"]] if s.get("day") else []
            if s.get("effort_minutes") is not None:
                bits.append(f"{s['effort_minutes']} min")
            fut = (s.get("automation") or {}).get("future_effort_minutes") if view == "current" else None
            if fut is not None:
                if s.get("effort_minutes") is not None:
                    bits.pop()
                bits.append(f"{s.get('effort_minutes', '?')}→{fut} min")
            if s.get("wait_hours"):
                bits.append(f"wait {s['wait_hours']}h")
            if bits:
                ax.text(x, y + BOX_H / 2 - 0.1, " · ".join(bits), fontsize=6.6, ha="center", va="center", color="#475569", zorder=4)
            if s.get("is_control"):
                ax.text(x + BOX_W / 2 - 0.02, y + BOX_H / 2 - 0.02, "◆", fontsize=10, color="#b91c1c", ha="right", va="bottom", zorder=4)

    # Edges
    for s in steps:
        for t, lbl in lay["out"][s["id"]]:
            is_back = (s["id"], t) in lay["back"]
            (x1, y1), (x2, y2) = lay["pos"][s["id"]], lay["pos"][t]
            span = lay["rank"][t] - lay["rank"][s["id"]]
            if is_back:
                rad = -0.35
            elif span > 1:
                rad = -0.18
            else:
                rad = 0.0
            cs = f"arc3,rad={rad}"
            ann = ax.annotate(
                "", xy=(x2, y2 + oy), xytext=(x1, y1 + oy),
                arrowprops=dict(arrowstyle="-|>", color="#94a3b8" if is_back else "#475569", lw=1.1,
                                linestyle="--" if is_back else "-", connectionstyle=cs,
                                patchA=patches[s["id"]], patchB=patches[t], shrinkA=2, shrinkB=2, mutation_scale=11),
                zorder=2,
            )
            if lbl:
                # midpoint of matplotlib's arc3 quadratic Bezier (y axis is inverted on this canvas)
                mx = (x1 + x2) / 2 - 0.5 * rad * (y2 - y1)
                my = (y1 + y2) / 2 + 0.5 * rad * (x2 - x1) + oy
                ax.text(mx, my, lbl, fontsize=7, ha="center", va="center", color="#334155",
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="#cbd5e1", lw=0.6), zorder=5)

    # Notes table
    if wrapped_rows:
        ty = oy + map_h + 0.3
        ax.text(MARGIN, ty, "Step notes", fontsize=11, fontweight="bold", color="#0f172a", va="center")
        ty += 0.2
        xs = [MARGIN]
        for f in fracs[:-1]:
            xs.append(xs[-1] + table_w * f)
        for ri, (cells, h) in enumerate(zip(wrapped_rows, row_h)):
            if ri == 0:
                ax.add_patch(Rectangle((MARGIN, ty), table_w, h, facecolor="#1e293b", edgecolor="none"))
            elif ri % 2 == 0:
                ax.add_patch(Rectangle((MARGIN, ty), table_w, h, facecolor="#f8fafc", edgecolor="none"))
            for ci, (lines, x0) in enumerate(zip(cells, xs)):
                color = "white" if ri == 0 else "#0f172a"
                weight = "bold" if ri == 0 or ci == 0 else "normal"
                if ri > 0 and header[ci] == "Cat." and lines[0] in CATEGORIES:
                    _, fill, stroke = CATEGORIES[lines[0]]
                    ax.add_patch(Rectangle((x0 + 0.02, ty + 0.03), table_w * fracs[ci] - 0.1, line_in + 0.02, facecolor=fill, edgecolor=stroke, lw=0.8))
                ax.text(x0 + 0.05, ty + 0.05, "\n".join(lines), fontsize=font_notes, va="top", ha="left", color=color, fontweight=weight, linespacing=1.25)
            ty += h
            ax.plot([MARGIN, MARGIN + table_w], [ty, ty], color="#e2e8f0", lw=0.6)

    written = []
    for fmt in formats:
        if fmt in ("png", "svg"):
            path = f"{out_base}.{fmt}"
            fig.savefig(path, dpi=dpi if fmt == "png" else None, facecolor="white")
            written.append(path)
    plt.close(fig)
    return written


# ----------------------------------------------------------------------------- Mermaid
def to_mermaid(steps, lanes, cat_of, view):
    def nid(i):
        return "n_" + "".join(ch if ch.isalnum() else "_" for ch in i)

    def lab(txt):
        return txt.replace('"', "#quot;")

    lines = ["flowchart LR"]
    for c, (_, fill, stroke) in CATEGORIES.items():
        dash = ",stroke-dasharray:4 3" if c == "ELIM" else ""
        lines.append(f"  classDef {c} fill:{fill},stroke:{stroke},color:#0f172a{dash}")
    lines.append("  classDef CTRL stroke:#b91c1c,stroke-width:3px")
    for k, l in enumerate(lanes):
        lines.append(f'  subgraph L{k}["{lab(l)}"]')
        for s in steps:
            if s["lane"] != l:
                continue
            t = s.get("type", "task")
            text = f"{s['id']} {s['name']}" if t == "task" else s["name"]
            if t == "task" and s.get("effort_minutes") is not None:
                fut = (s.get("automation") or {}).get("future_effort_minutes") if view == "current" else None
                text += f"<br/>{s['effort_minutes']}" + (f"→{fut}" if fut is not None else "") + " min"
            if s.get("assumed"):
                text += "<br/>(ASSUMED)"
            text = lab(text)
            if t == "decision":
                shape = f'{{"{text}"}}'
            elif t in ("start", "end"):
                shape = f'(["{text}"])'
            else:
                shape = f'["{text}"]'
            lines.append(f"    {nid(s['id'])}{shape}")
        lines.append("  end")
    for s in steps:
        for t, lbl in edges_of(s):
            arrow = f" -- {lab(lbl)} --> " if lbl else " --> "
            lines.append(f"  {nid(s['id'])}{arrow}{nid(t)}")
    for s in steps:
        c = cat_of(s)
        if c in CATEGORIES:
            lines.append(f"  class {nid(s['id'])} {c}")
        if s.get("is_control"):
            lines.append(f"  class {nid(s['id'])} CTRL")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------- draw.io
def to_drawio(model, steps, lanes, lay, cat_of, view):
    px = 80  # pixels per inch
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    lane_ids = {}
    W = lay["width"] - MARGIN
    for k, l in enumerate(lanes):
        lid = f"lane{k}"
        lane_ids[l] = lid
        y = lay["lane_top"][l] * px
        h = lay["lane_h"][l] * px
        cells.append(
            f'<mxCell id="{lid}" value={quoteattr(l)} style="swimlane;horizontal=0;startSize=40;fillColor=#f1f5f9;strokeColor=#cbd5e1;fontStyle=1;html=1;" vertex="1" parent="1">'
            f'<mxGeometry x="0" y="{y:.0f}" width="{W * px:.0f}" height="{h:.0f}" as="geometry"/></mxCell>'
        )
    for s in steps:
        x, y = lay["pos"][s["id"]]
        lane = s["lane"]
        c = cat_of(s)
        _, fill, stroke = CATEGORIES.get(c, NEUTRAL)
        t = s.get("type", "task")
        w, h = BOX_W * px, BOX_H * px
        if t == "decision":
            shape = "rhombus;"
        elif t in ("start", "end"):
            shape = "ellipse;"
            fill, stroke = "#0f172a", "#0f172a"
        else:
            shape = "rounded=1;"
        font = "fontColor=#ffffff;" if t in ("start", "end") else ""
        ctrl = "strokeWidth=3;strokeColor=#b91c1c;" if s.get("is_control") else f"strokeColor={stroke};"
        val = f"<b>{escape(s['id'])}</b> {escape(s['name'])}" if t == "task" else escape(s["name"])
        if t == "task" and s.get("effort_minutes") is not None:
            fut = (s.get("automation") or {}).get("future_effort_minutes") if view == "current" else None
            val += f"<br><i>{s['effort_minutes']}{'→' + str(fut) if fut is not None else ''} min</i>"
        if c:
            val += f"<br><b>{c}</b>"
        if s.get("assumed"):
            val += "<br><i>(ASSUMED)</i>"
            ctrl += "dashed=1;"
        rel_x = (x - BOX_W / 2) * px - MARGIN * px
        rel_y = (y - lay["lane_top"][lane] - BOX_H / 2) * px
        tooltip = ""
        a = s.get("automation") or {}
        if a.get("recommendation"):
            tooltip = f' tooltip={quoteattr(a["recommendation"])}'
        cells.append(
            f'<mxCell id={quoteattr("n_" + s["id"])} value={quoteattr(val)}{tooltip} style="{shape}whiteSpace=wrap;html=1;fillColor={fill};{ctrl}{font}fontSize=11;" vertex="1" parent="{lane_ids[lane]}">'
            f'<mxGeometry x="{rel_x:.0f}" y="{rel_y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>'
        )
    e = 0
    for s in steps:
        for t, lbl in edges_of(s):
            e += 1
            dashed = "dashed=1;" if (s["id"], t) in lay["back"] else ""
            cells.append(
                f'<mxCell id="e{e}" value={quoteattr(lbl)} style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;{dashed}" edge="1" parent="1" source={quoteattr("n_" + s["id"])} target={quoteattr("n_" + t)}>'
                f'<mxGeometry relative="1" as="geometry"/></mxCell>'
            )
    name = escape(f"{model['process'].get('name', 'Process')} - {view}")
    return (
        f'<mxfile host="process-consultant"><diagram name="{name}"><mxGraphModel grid="1" gridSize="10" page="0">'
        f'<root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>\n'
    )


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--view", choices=["current", "future", "both"], default="both")
    ap.add_argument("--no-notes", action="store_true", help="only render the map-only image (skip the _with_notes version)")
    ap.add_argument("--as-is", action="store_true",
                    help="render the current state without automation colours/notes (Stage 3 view), even after Stage 4")
    ap.add_argument("--formats", default="png,svg,mmd,drawio")
    args = ap.parse_args()
    formats = [f.strip() for f in args.formats.split(",") if f.strip()]

    try:
        model = load_model(args.model)
    except ModelError as e:
        fail(str(e))
    os.makedirs(args.out, exist_ok=True)
    base = slug(model["process"].get("name"))
    if args.as_is:
        model = json.loads(json.dumps(model))
        for st in model["steps"]:
            st.pop("automation", None)
        model.pop("future_steps", None)
        base += "_asis"
    views = ["current", "future"] if args.view == "both" else [args.view]
    if "future" in views and not model.get("future_steps"):
        if args.view == "future":
            fail("No future_steps in the model.")
        views = ["current"]

    written = []
    for view in views:
        steps, cat_of, _ = get_view(model, view)
        try:
            lanes, warnings = validate(steps, model.get("lanes"), view)
        except ModelError as e:
            fail(str(e))
        for w in warnings:
            print(f"WARNING: {w}", file=sys.stderr)
        lay = compute_layout(steps, lanes)
        out_base = os.path.join(args.out, f"{base}_{view}")
        img_formats = [f for f in formats if f in ("png", "svg")]
        if img_formats:
            try:
                # map only (readable inline in chat) + map with step-notes table (the full deliverable)
                written += render_image(model, view, steps, lanes, lay, cat_of, out_base, ["png"] if "png" in img_formats else [], notes=False)
                if not args.no_notes:
                    written += render_image(model, view, steps, lanes, lay, cat_of, out_base + "_with_notes", img_formats, notes=True)
            except ImportError:
                print("WARNING: matplotlib not available - skipping PNG/SVG; use the Mermaid file.", file=sys.stderr)
        if "mmd" in formats:
            with open(out_base + ".mmd", "w", encoding="utf-8") as f:
                f.write(to_mermaid(steps, lanes, cat_of, view))
            written.append(out_base + ".mmd")
        if "drawio" in formats:
            with open(out_base + ".drawio", "w", encoding="utf-8") as f:
                f.write(to_drawio(model, steps, lanes, lay, cat_of, view))
            written.append(out_base + ".drawio")

    m = metrics(model)
    mpath = os.path.join(args.out, f"{base}_metrics.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    written.append(mpath)
    print(json.dumps(m, indent=2))
    print("\nWrote:\n  " + "\n  ".join(written))


if __name__ == "__main__":
    main()
