# gapfinder: ignore-file
"""Regression tests for the gap-finder scripts and skill docs.

Run:  python -m unittest discover -s tests -v      (from the skill folder)
Only the standard library is used. Fixture projects are generated in temp dirs so
no secret-like strings are committed to the skill.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
FAKE_STRIPE = "sk_live_" + "4eC39HqLyjWDarjtT1zdp7dc"
FAKE_JWT_SECRET = "supersecret" + "value1234567890"
FAKE_DB_PW = "hunter2" + "pw"


def make(files):
    d = tempfile.mkdtemp(prefix="gf_")
    for rel, content in files.items():
        p = Path(d, rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return d


def run(script, *args, check=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise AssertionError(f"{script} failed: {r.stderr}")
    return r


def scan(path, *args):
    return json.loads(run("scan_gaps.py", path, "--json", *args).stdout)


def inventory(path, *args):
    return json.loads(run("inventory.py", path, "--json", *args).stdout)


def has(findings, cat, needle=""):
    return any(f["category"] == cat and needle in (f["detail"] + f["location"]) for f in findings["findings"])


def routes(inv):
    return {(r["method"], r["path"]) for r in inv["routes"]}


class TempCase(unittest.TestCase):
    def setUp(self):
        self._dirs = []

    def tearDown(self):
        for d in self._dirs:
            shutil.rmtree(d, ignore_errors=True)

    def proj(self, files):
        d = make(files)
        self._dirs.append(d)
        return d


class ScannerTests(TempCase):
    def test_unquoted_env_secrets_detected_and_values_never_printed(self):
        d = self.proj({".env": f"STRIPE_SECRET={FAKE_STRIPE}\nJWT_SECRET={FAKE_JWT_SECRET}\nDATABASE_URL=postgres://admin:{FAKE_DB_PW}@db:5432/app\n", "a.py": "x = 1\n"})
        r = run("scan_gaps.py", d, "--only", "secrets")
        out = r.stdout
        for secret in (FAKE_STRIPE, FAKE_JWT_SECRET, FAKE_DB_PW):
            self.assertNotIn(secret, out, "secret value leaked into output")
        res = scan(d, "--only", "secrets")
        self.assertTrue(has(res, "secrets", "Stripe live secret key"))
        self.assertTrue(has(res, "secrets", "JWT_SECRET"))
        self.assertTrue(has(res, "secrets", "embedded password"))
        self.assertTrue(has(res, "secrets", "not excluded by .gitignore"))

    def test_env_example_not_flagged(self):
        d = self.proj({".env.example": "STRIPE_SECRET=your-key-here\nAPI_TOKEN=changeme123\n", "a.py": "x = 1\n"})
        self.assertFalse(has(scan(d, "--only", "secrets"), "secrets"))

    def test_gitignored_env_is_quiet(self):
        d = self.proj({".env": f"STRIPE_SECRET={FAKE_STRIPE}\n", ".gitignore": ".env\n", "a.py": "x = 1\n"})
        self.assertFalse(has(scan(d, "--only", "secrets"), "secrets"))

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_tracked_env_flagged(self):
        d = self.proj({".env": f"STRIPE_SECRET={FAKE_STRIPE}\n", "a.py": "x = 1\n"})
        subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        subprocess.run(["git", "add", ".env"], cwd=d, check=True)
        self.assertTrue(has(scan(d, "--only", "secrets"), "secrets", "TRACKED by git"))

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_tracked_but_gitignored_env_still_flagged(self):
        d = self.proj({".env": f"STRIPE_SECRET={FAKE_STRIPE}\n", ".gitignore": ".env\n", "a.py": "x = 1\n"})
        subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        subprocess.run(["git", "add", "-f", ".env"], cwd=d, check=True)
        self.assertTrue(has(scan(d, "--only", "secrets"), "secrets", "TRACKED by git"))

    def test_suppression_inline_file_and_ignorefile(self):
        d = self.proj({
            "a.py": "eval(x)  # gapfinder: ignore\nexec(y)\n",
            "b.py": "# gapfinder: ignore-file\neval(z)\n",
            "c.py": "eval(q)\n",
            ".gapfinderignore": "c.py insecure\n",
        })
        res = scan(d, "--only", "insecure")
        locs = [f["location"] for f in res["findings"]]
        self.assertEqual(locs, ["a.py:2"])

    def test_github_workflows_detected(self):
        d = self.proj({".github/workflows/ci.yml": "on: push\n", "a.py": "print(1)\n"})
        self.assertFalse(any("CI configuration" in m for m in scan(d)["missing_standard_files"]))

    def test_single_file_scan(self):
        d = self.proj({"b.py": "exec(y)\n", "other.py": "eval(x)\n"})
        res = scan(os.path.join(d, "b.py"), "--only", "insecure")
        self.assertEqual([f["location"] for f in res["findings"]], ["b.py:1"])

    def test_stubs_swallowed_and_markers(self):
        d = self.proj({"a.py": "def f(x):\n    pass\n\ntry:\n    1/0\nexcept:\n    pass\n# TODO: handle this\n",
                       "b.js": "function g() { throw new Error('not implemented'); }\ntry { x() } catch (e) {}\n"})
        res = scan(d)
        self.assertTrue(has(res, "stubs", "Python def 'f'"))
        self.assertTrue(has(res, "stubs", "JS 'not implemented'"))
        self.assertTrue(has(res, "swallowed", "except: pass"))
        self.assertTrue(has(res, "swallowed", "empty catch"))
        self.assertTrue(has(res, "markers", "TODO"))

    def test_js_regex_exec_is_not_flagged(self):
        d = self.proj({"a.js": "const m = /a(b)/.exec(s); re.exec(t);\n"})
        self.assertFalse(has(scan(d, "--only", "insecure"), "insecure"))

    def test_orphans_and_framework_entry_files(self):
        d = self.proj({
            "pkg/models.py": "class A: ...\n",
            "pkg/used_helper.py": "def go(): return 1\n",
            "pkg/lonely_module.py": "def alone(): return 2\n",
            "pkg/main.py": "from pkg.used_helper import go\nprint(go())\n",
        })
        res = scan(d, "--only", "orphans")
        flagged = [f["location"] for f in res["findings"]]
        self.assertIn("pkg/lonely_module.py", flagged)
        self.assertNotIn("pkg/models.py", flagged)
        self.assertNotIn("pkg/used_helper.py", flagged)

    def test_undocumented_env_vars(self):
        d = self.proj({"a.js": "const k = process.env.MY_SECRET_THING; const p = process.env.DOCUMENTED_VAR;\n", "README.md": "Set DOCUMENTED_VAR before running.\n"})
        res = scan(d, "--only", "env-undocumented")
        self.assertTrue(has(res, "env-undocumented", "MY_SECRET_THING"))
        self.assertFalse(has(res, "env-undocumented", "DOCUMENTED_VAR"))

    def test_max_files_marks_truncated(self):
        d = self.proj({f"f{i}.py": "x = 1\n" for i in range(10)})
        self.assertTrue(scan(d, "--max-files", "3")["meta"]["truncated"])

    def test_docker_html_package_hygiene(self):
        d = self.proj({"Dockerfile": "FROM node:latest\nRUN curl http://x/y.sh | sh\n",
                       "index.html": "<html><body><img src='a.png'></body></html>\n",
                       "package.json": '{"name":"x","scripts":{"test":"echo \\"Error: no test specified\\" && exit 1"}}'})
        res = scan(d)
        self.assertTrue(has(res, "docker", "unpinned base image"))
        self.assertTrue(has(res, "docker", "pipes remote script"))
        self.assertTrue(has(res, "html", "missing <title>"))
        self.assertTrue(has(res, "html", "without alt"))
        self.assertTrue(has(res, "package", "no test specified"))

    def test_performance_smoke(self):
        files = {f"pkg{i % 10}/mod{i}.js": "\n".join(f"function f{i}_{j}(a){{ return a + {j}; }}" for j in range(80)) for i in range(400)}
        d = self.proj(files)
        t = time.time()
        run("scan_gaps.py", d, "--json")
        self.assertLess(time.time() - t, 30, "scanner too slow on 400 files")


class InventoryTests(TempCase):
    def test_express_chain_and_mount_prefix(self):
        d = self.proj({"api.js": (
            "const express = require('express');\nconst app = express();\nconst router = express.Router();\n"
            "router.route('/things').get(list).post(create);\nrouter.get('/things/:id', show);\n"
            "router.delete('/things/:id', remove);\napp.use('/api/v1', router);\n")})
        r = routes(inventory(d))
        self.assertTrue({("GET", "/api/v1/things"), ("POST", "/api/v1/things"), ("GET", "/api/v1/things/:id"), ("DELETE", "/api/v1/things/:id")} <= r, r)

    def test_express_cross_file_mount(self):
        d = self.proj({
            "routes/items.js": "const router = require('express').Router();\nrouter.get('/', list);\nrouter.post('/', create);\nmodule.exports = router;\n",
            "server.js": "const express = require('express');\nconst items = require('./routes/items');\nconst app = express();\napp.use('/items', items);\n",
        })
        self.assertTrue({("GET", "/items"), ("POST", "/items")} <= routes(inventory(d)))

    def test_flask_blueprint_prefix(self):
        d = self.proj({"bp.py": "from flask import Blueprint\nbp = Blueprint('u', __name__, url_prefix='/users')\n@bp.route('/', methods=['GET','POST'])\ndef a(): ...\n@bp.route('/<int:uid>')\ndef b(uid): ...\n"})
        self.assertTrue({("GET", "/users"), ("POST", "/users"), ("GET", "/users/:id")} <= routes(inventory(d)))

    def test_fastapi_include_router_prefix_is_additive(self):
        d = self.proj({
            "app/main.py": "from fastapi import FastAPI\nfrom app.routers import items\napp = FastAPI()\napp.include_router(items.router, prefix='/api')\n",
            "app/routers/items.py": "from fastapi import APIRouter\nrouter = APIRouter(prefix='/items')\n@router.get('/')\ndef l(): ...\n@router.post('/')\ndef c(): ...\n",
        })
        self.assertTrue({("GET", "/api/items"), ("POST", "/api/items")} <= routes(inventory(d)))

    def test_django_include_prefix(self):
        d = self.proj({
            "proj/urls.py": "from django.urls import path, include\nurlpatterns = [path('api/', include('shop.urls'))]\n",
            "shop/urls.py": "from django.urls import path\nurlpatterns = [path('items/', views.items), path('items/<int:pk>/', views.item)]\n",
        })
        r = routes(inventory(d))
        self.assertIn(("ANY", "/api/items"), r)
        self.assertIn(("ANY", "/api/items/:id"), r)

    def test_spring_class_prefix(self):
        d = self.proj({"PetController.java": '@RestController\n@RequestMapping("/api/pets")\npublic class PetController {\n  @GetMapping("/{id}")\n  public Pet get() {}\n  @PostMapping\n  public Pet create() {}\n}\n'})
        self.assertTrue({("GET", "/api/pets/:id"), ("POST", "/api/pets")} <= routes(inventory(d)))

    def test_go_group_prefix(self):
        d = self.proj({"main.go": 'package main\nfunc main() {\n  r := gin.Default()\n  v1 := r.Group("/v1")\n  v1.GET("/users", list)\n  v1.POST("/users", create)\n}\n'})
        self.assertTrue({("GET", "/v1/users"), ("POST", "/v1/users")} <= routes(inventory(d)))

    def test_nextjs_app_router(self):
        d = self.proj({"app/api/things/route.ts": "export async function GET() {}\nexport async function POST() {}\n"})
        self.assertTrue({("GET", "/api/things"), ("POST", "/api/things")} <= routes(inventory(d)))

    def test_counterpart_gaps(self):
        d = self.proj({"s.js": "const express = require('express');\nconst app = express();\napp.get('/items', l);\napp.post('/items', c);\napp.get('/items/:id', g);\napp.post('/login', lg);\napp.get('/a', x);\n"})
        gaps = " | ".join(g["finding"] for g in inventory(d)["counterpart_gaps"])
        self.assertIn("no DELETE /items/:id", gaps)
        self.assertIn("no PUT/PATCH /items/:id", gaps)
        self.assertIn("login route without logout", gaps)

    def test_frontend_calls_without_backend_route(self):
        d = self.proj({"s.js": "const express = require('express');\nconst app = express();\napp.get('/items', l);\n", "client/api.js": "fetch('/api/items'); fetch('/nope');\n"})
        broken = [b["path"] for b in inventory(d)["frontend_calls_without_backend_route"]]
        self.assertEqual(broken, ["/nope"])

    def test_openapi_drift(self):
        spec = json.dumps({"openapi": "3.0.0", "paths": {"/items": {"get": {}, "post": {}}, "/items/{id}": {"delete": {}}}})
        d = self.proj({"openapi.json": spec, "s.js": "const express = require('express');\nconst app = express();\napp.get('/items', l);\napp.get('/extra', e);\n"})
        drift = " | ".join(x["finding"] + " " + x["why"] for x in inventory(d)["spec_drift"])
        self.assertIn("POST /items", drift)
        self.assertIn("DELETE /items/:id", drift)
        self.assertIn("/extra", drift)

    def test_graphql_field_without_resolver(self):
        d = self.proj({"schema.graphql": "type Query {\n  users: [User]\n  ghostField: String\n}\n", "r.js": "const resolvers = { Query: { users: () => [] } };\n"})
        drift = " | ".join(x["finding"] for x in inventory(d)["spec_drift"])
        self.assertIn("ghostField", drift)
        self.assertNotIn("GraphQL field users", drift)

    def test_single_file_inventory(self):
        d = self.proj({"s.js": "const express = require('express');\nconst app = express();\napp.get('/a', l);\n"})
        self.assertIn(("GET", "/a"), routes(inventory(os.path.join(d, "s.js"))))


class ReportTests(TempCase):
    def test_make_report_runs_and_marks_unverified(self):
        d = self.proj({"a.py": "eval(x)\n"})
        out = run("make_report.py", d).stdout
        self.assertIn("UNVERIFIED", out)
        self.assertIn("## Critical", out)


class DocConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.refs = {p.stem for p in (ROOT / "references").glob("*.md")}

    def test_skill_md_frontmatter(self):
        text = (ROOT / "SKILL.md").read_text()
        self.assertTrue(text.startswith("---\nname: gap-finder\n"))
        self.assertIn("description:", text.split("---")[1])

    def test_reference_index_matches_folder(self):
        text = (ROOT / "SKILL.md").read_text()
        index = text.split("## Reference index")[1].split("## How to write")[0]
        names = set(re.findall(r"`([a-z0-9\-]+)`", index))
        self.assertEqual(sorted(self.refs - names), [], "reference files missing from the SKILL.md index")
        self.assertEqual(sorted(n for n in names if n not in self.refs and n != "md"), [], "index names with no file")

    def test_backticked_md_links_resolve(self):
        bad = []
        for f in list((ROOT / "references").glob("*.md")) + [ROOT / "SKILL.md"]:
            for m in re.findall(r"`((?:references/|assets/)?[a-z0-9\-]+\.md)`", f.read_text()):
                name = m.split("/")[-1]
                exists = (ROOT / m).exists() or (ROOT / "references" / name).exists() or (ROOT / "assets" / name).exists()
                if not exists:
                    bad.append((f.name, m))
        self.assertEqual(bad, [])

    def test_project_types_load_names_exist(self):
        bad = set()
        for line in (ROOT / "references" / "project-types.md").read_text().splitlines():
            if line.startswith("|") and not line.startswith("|---") and not line.startswith("| Type"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) == 4:
                    bad |= {n.strip() for n in cells[3].split(",") if n.strip() and n.strip() not in self.refs}
        self.assertEqual(sorted(bad), [])

    def test_scripts_have_help(self):
        for s in ("scan_gaps.py", "inventory.py", "make_report.py"):
            self.assertEqual(run(s, "--help").returncode, 0)

    def test_scanner_clean_on_itself(self):
        res = scan(str(ROOT), "--min-severity", "medium")
        self.assertEqual(res["findings"], [], res["findings"][:5])


if __name__ == "__main__":
    unittest.main()
