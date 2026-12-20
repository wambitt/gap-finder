#!/usr/bin/env python3
"""audit_deps.py - optional dependency vulnerability check using the project's own audit tools.

Usage:
    python3 audit_deps.py PROJECT_DIR [--timeout 60] [--json]

Runs `npm audit`, `pip-audit`, `cargo audit`, or `bundle-audit` only when the matching manifest exists AND the tool is
installed. It needs network access to the advisory databases. When a check cannot run, it prints NOT CHECKED with the
reason; it never reports "no vulnerabilities" for a check that did not run. Output is a list of leads, not conclusions.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common  # noqa: E402,F401  (version guard)

CHECKS = [
    # (ecosystem, manifest files, tool, command)
    ("npm", ("package-lock.json", "npm-shrinkwrap.json"), "npm", ["npm", "audit", "--json"]),
    ("python", ("requirements.txt",), "pip-audit", ["pip-audit", "-r", "requirements.txt", "-f", "json"]),
    ("rust", ("Cargo.lock",), "cargo-audit", ["cargo", "audit", "--json"]),
    ("ruby", ("Gemfile.lock",), "bundle-audit", ["bundle-audit", "check"]),
]


def summarize(eco, out):
    """Return a short human line from a tool's output without echoing advisory text wholesale."""
    try:
        data = json.loads(out)
    except ValueError:
        lines = [l for l in out.splitlines() if l.strip()]
        return f"{len(lines)} lines of output; read them directly"
    if eco == "npm":
        meta = (data.get("metadata") or {}).get("vulnerabilities") or {}
        total = sum(v for k, v in meta.items() if k != "total" and isinstance(v, int))
        detail = ", ".join(f"{k}: {v}" for k, v in meta.items() if k != "total" and v)
        return f"{total} vulnerable packages ({detail or 'none'})"
    if eco == "python":
        deps = data.get("dependencies", data if isinstance(data, list) else [])
        vuln = [d for d in deps if d.get("vulns")]
        return f"{len(vuln)} packages with known vulnerabilities"
    if eco == "rust":
        found = (data.get("vulnerabilities") or {}).get("count", 0)
        return f"{found} vulnerable crates"
    return "see tool output"


def parse_json(text):
    """Parsed JSON, or None when the output is not JSON (plain-text tools)."""
    try:
        return json.loads(text or "null")
    except ValueError:
        return None


def run_checks(project, timeout):
    results = []
    for eco, manifests, tool, cmd in CHECKS:
        present = [m for m in manifests if os.path.exists(os.path.join(project, m))]
        if not present:
            continue
        if not shutil.which(cmd[0]):
            results.append({"ecosystem": eco, "status": "NOT CHECKED", "reason": f"{tool} is not installed"})
            continue
        try:
            proc = subprocess.run(cmd, cwd=project, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            results.append({"ecosystem": eco, "status": "NOT CHECKED", "reason": f"timed out after {timeout}s (is the network available?)"})
            continue
        except OSError as e:
            results.append({"ecosystem": eco, "status": "NOT CHECKED", "reason": str(e)})
            continue
        err = (proc.stderr or "").lower()
        if proc.returncode not in (0, 1) or any(w in err for w in ("enotfound", "eai_again", "network", "could not resolve", "connection")):
            results.append({"ecosystem": eco, "status": "NOT CHECKED", "reason": "tool failed or the advisory database was unreachable (network off?)"})
            continue
        parsed = parse_json(proc.stdout)
        if isinstance(parsed, dict) and parsed.get("error"):
            results.append({"ecosystem": eco, "status": "NOT CHECKED", "reason": "the tool returned an error (often no network or no lockfile)"})
            continue
        status = "CLEAN (per advisory DB)" if proc.returncode == 0 else "VULNERABILITIES REPORTED"
        results.append({"ecosystem": eco, "status": status, "summary": summarize(eco, proc.stdout or proc.stderr)})
    if not results:
        results.append({"ecosystem": "-", "status": "NOT CHECKED", "reason": "no lockfile/manifest found for npm, pip-audit, cargo, or bundler"})
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project")
    ap.add_argument("--timeout", type=int, default=60, help="seconds to wait for each audit tool")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    a = ap.parse_args()
    if not os.path.isdir(a.project):
        sys.exit(f"not a directory: {a.project}")
    res = run_checks(a.project, a.timeout)
    if a.json:
        print(json.dumps(res, indent=2))
        return
    print(f"DEPENDENCY AUDIT: {a.project}\n" + "=" * 72)
    for r in res:
        extra = r.get("summary") or r.get("reason", "")
        print(f"  [{r['ecosystem']}] {r['status']}: {extra}")
    print("\nNOTE: leads only. Confirm in the advisory and check whether the vulnerable code path is reachable.")


if __name__ == "__main__":
    main()
