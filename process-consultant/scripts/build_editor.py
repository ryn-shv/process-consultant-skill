#!/usr/bin/env python3
"""Create the interactive workflow editor (a single offline HTML file) for a process model.

The user opens it in any browser, inspects the flowchart and every step's details (tools, times, assumptions,
recommendations, evidence), edits, comments, confirms assumptions, and clicks "Save reviewed file". That downloads
<slug>_model_reviewed.json, which they upload back to ChatGPT; then run model_diff.py to see exactly what changed.

Usage:
  python build_editor.py model.json --out outputs/
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_utils import ModelError, fail, load_model, slug, validate  # noqa: E402

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "workflow-editor.html")
PLACEHOLDER = "__MODEL_JSON__"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()
    try:
        model = load_model(args.model)
        validate(json.loads(json.dumps(model["steps"])), model.get("lanes"), "current")
        if model.get("future_steps"):
            validate(json.loads(json.dumps(model["future_steps"])), model.get("lanes"), "future")
    except ModelError as e:
        fail(str(e))
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    if html.count(PLACEHOLDER) != 1:
        fail("Editor template is missing its data placeholder.")
    # Escape so model text can never close the <script> tag or inject markup
    data = json.dumps(model, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    html = html.replace(PLACEHOLDER, data)
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"{slug(model['process'].get('name'))}_workflow_editor.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote: {path}")
    print("Tell the user: download it, open it in a browser (Chrome/Edge), review and edit, click "
          "'Save reviewed file', then upload the *_model_reviewed.json here.")


if __name__ == "__main__":
    main()
