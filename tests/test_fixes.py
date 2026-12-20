"""Regression tests for gaps found in the self-audit: nested prefixes, import fallback, audit_deps, packaging."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True)


def project(files):
    d = tempfile.TemporaryDirectory()
    for name, body in files.items():
        p = Path(d.name) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    return d


class NestedPrefixes(unittest.TestCase):
    def test_axum_nest_is_prefixed_and_nested_twice(self):
        src = 'use axum::Router;\nfn m(){ Router::new().route("/a", get(a)).nest("/api", Router::new().route("/b", post(b)).nest("/v1", Router::new().route("/c", get(c)))); }\n'
        with project({"src/main.rs": src, "Cargo.toml": 'axum = "0.7"'}) as d:
            out = run("inventory.py", d).stdout
        for path in ("/a", "/api/b", "/api/v1/c"):
            self.assertRegex(out, re.escape(path) + r"\s")
        self.assertNotRegex(out, r"POST\s+/b\s")

    def test_non_literal_prefix_warns(self):
        src = 'use axum::Router;\nfn m(p:&str){ Router::new().nest(p, Router::new().route("/b", get(b))); }\n'
        with project({"src/main.rs": src, "Cargo.toml": 'axum = "0.7"'}) as d:
            out = run("inventory.py", d).stdout
        self.assertIn("prefixes could not be resolved", out)


class ImportFallback(unittest.TestCase):
    def test_starlette_without_manifest_warns(self):
        src = "from starlette.applications import Starlette\napp = Starlette()\n"
        with project({"app.py": src}) as d:
            out = run("inventory.py", d).stdout
        self.assertIn("Starlette", out)
        self.assertIn("does not support", out)

    def test_empty_inventory_with_many_files_warns(self):
        with project({f"m{i}.py": "x = 1\n" for i in range(6)}) as d:
            out = run("inventory.py", d).stdout
        self.assertIn("0 routes and no server framework", out)


class AuditDeps(unittest.TestCase):
    def test_no_manifest_is_not_checked(self):
        with project({"a.txt": "x"}) as d:
            res = json.loads(run("audit_deps.py", d, "--json").stdout)
        self.assertEqual(res[0]["status"], "NOT CHECKED")

    def test_missing_tool_is_never_reported_clean(self):
        with project({"Gemfile.lock": "GEM\n"}) as d:
            res = json.loads(run("audit_deps.py", d, "--json").stdout)
        if not __import__("shutil").which("bundle-audit"):
            self.assertEqual(res[0]["status"], "NOT CHECKED")


class SkillMetadata(unittest.TestCase):
    def test_description_fits_the_1024_char_limit(self):
        text = (ROOT / "SKILL.md").read_text()
        desc = re.search(r"^description: (.*)$", text, re.M).group(1)
        self.assertLess(len(desc), 1024)

    def test_report_template_records_scope_and_clean_areas(self):
        text = (ROOT / "assets" / "report-template.md").read_text()
        for needle in ("Scope applied", "Already known", "Checked, no gaps found", "Not checked"):
            self.assertIn(needle, text)

    def test_skill_md_has_known_gaps_and_no_memory_specifics_rules(self):
        text = (ROOT / "SKILL.md").read_text()
        for needle in ("Already known", "Nothing specific from memory", "Honest numbers", "Scope applied"):
            self.assertIn(needle, text)


class Packaging(unittest.TestCase):
    def test_docs_use_python3(self):
        for f in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            self.assertNotRegex(f.read_text(), r"(?<![\w/.-])python (\$S|-m|scripts/)", f.name)

    def test_scripts_parse_on_python_38(self):
        import ast
        for f in SCRIPTS.glob("*.py"):
            ast.parse(f.read_text(), feature_version=(3, 8))


if __name__ == "__main__":
    unittest.main()
