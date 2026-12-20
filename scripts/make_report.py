#!/usr/bin/env python3
# gapfinder: ignore-file
"""make_report.py - turn scanner + inventory output into a DRAFT gap report skeleton.

Every entry is marked UNVERIFIED: read the code, confirm or drop each one, fill in
"Why" and "Fix", then delete this banner. Secret values are never included.

Usage:
    python3 make_report.py PROJECT_DIR [--out draft.md]
    python3 make_report.py --scan scan.json --inventory inventory.json [--out draft.md]
"""
import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from scan_gaps import CATEGORIES  # noqa: E402

TIER = {"high": "Critical", "medium": "Important", "low": "Nice to have"}


def run_json(script, target):
    r = subprocess.run([sys.executable, os.path.join(HERE, script), target, "--json"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{script} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--scan")
    ap.add_argument("--inventory")
    ap.add_argument("--out")
    ap.add_argument("--max-locations", type=int, default=5)
    a = ap.parse_args()
    if a.scan and a.inventory:
        scan, inv = json.load(open(a.scan)), json.load(open(a.inventory))
        name = os.path.basename(scan.get("root", "project"))
    elif a.path:
        scan, inv = run_json("scan_gaps.py", a.path), run_json("inventory.py", a.path)
        name = os.path.basename(os.path.abspath(a.path))
    else:
        ap.error("give a project path, or both --scan and --inventory")

    tiers = defaultdict(list)  # tier -> [(title, [evidence], why)]
    by_cat = defaultdict(list)
    for f in scan["findings"]:
        by_cat[f["category"]].append(f)
    for cat, items in by_cat.items():
        sev, desc = CATEGORIES.get(cat, ("low", cat))
        ev = [f"`{x['location']}` {x['detail']}" for x in items[: a.max_locations]]
        if len(items) > a.max_locations:
            ev.append(f"... and {len(items) - a.max_locations} more")
        tiers[TIER[sev]].append((f"{desc} ({len(items)} lead{'s' if len(items) != 1 else ''})", ev, ""))
    for key, label in (("counterpart_gaps", "missing counterpart"), ("spec_drift", "spec/code drift")):
        for g in inv.get(key, []):
            tiers[TIER[g["severity"]]].append((f"{g['finding']}", [f"inventory heuristic: {label}"], g["why"]))
    ui = inv.get("ui_cli_gaps", [])
    for finding in sorted({g["finding"] for g in ui}):
        locs = [g for g in ui if g["finding"] == finding]
        ev = [f"`{g['location']}`" for g in locs[: a.max_locations]]
        tiers[TIER[locs[0]["severity"]]].append((f"{finding} ({len(locs)})", ev, "UI/CLI completeness"))
    if inv.get("frontend_calls_without_backend_route"):
        ev = [f"`{x['location']}` {x['path']}" for x in inv["frontend_calls_without_backend_route"][: a.max_locations]]
        tiers["Important"].append(("Frontend calls with no matching backend route", ev, "may be proxied or external"))
    if inv.get("models_never_referenced"):
        ev = [f"`{x['location']}` {x['name']}" for x in inv["models_never_referenced"][: a.max_locations]]
        tiers["Nice to have"].append(("Data models never referenced elsewhere", ev, "possibly unfinished feature"))

    out = []
    w = out.append
    w(f"# Gap report (DRAFT): {name}\n")
    w("> **Draft generated from script leads. Every item is UNVERIFIED.** Read the code, confirm or drop each entry,")
    w("> add *Why it matters* and *Fix*, then delete this banner. Never paste secret values into the final report.\n")
    w(f"**Scope:** {scan['file_count']} files scanned; {scan['source_files']} source, {scan['test_files']} test (ratio {scan['test_to_source_ratio']})")
    if scan.get("framework_hints"):
        w(f"**Detected:** {', '.join(scan['framework_hints'])}")
    if scan.get("meta", {}).get("truncated"):
        w("**Note:** scan was truncated by --max-files; results are partial.")
    w(f"**Routes found:** {len(inv.get('routes', []))}  |  **Models:** {len(inv.get('models', []))}")
    if scan.get("meta", {}).get("generated_files_skipped"):
        w(f"**Skipped:** {scan['meta']['generated_files_skipped']} minified/generated files (only checked for leaked keys)")
    for warn in inv.get("warnings", []):
        w(f"\n> **Inventory warning:** {warn}")
    w("")
    w("## Summary\n\n<fill in last: what it is, how complete it looks, biggest gap>\n")
    n = 0
    for tier in ("Critical", "Important", "Nice to have"):
        w(f"## {tier}\n")
        if not tiers[tier]:
            w("_(no leads at this level)_\n")
            continue
        for title, ev, why in tiers[tier]:
            n += 1
            w(f"### {n}. {title}  (UNVERIFIED)")
            for e in ev:
                w(f"- **Evidence:** {e}")
            w(f"- **Why it matters:** {why or '<fill in>'}")
            w("- **Fix:** <fill in>")
            w("- **Effort:** <S/M/L>\n")
    w("## Missing standard files / setup\n")
    for m in scan.get("missing_standard_files") or ["(none detected)"]:
        w(f"- {m}")
    w("\n## Not checked\n\n- <list areas you could not assess and why>\n")
    w("## Suggested order of work\n\n1. \n2. \n3. \n")
    text = "\n".join(out)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (AttributeError, ValueError):
        pass
    main()
