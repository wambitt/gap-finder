# gapfinder: ignore-file
"""Round-2 regression tests: secret coverage, precision, frameworks, warnings, CI mode, flags, docs.

Fixtures are generated in temp dirs; secret-like strings are assembled at run time."""
import json
import os
import re
import unittest

from test_scripts import ROOT, SCRIPTS, TempCase, has, inventory, routes, run, scan

KEY = "sk-" + "a1B2c3D4e5F6g7H8i9J0" * 3
PW = "Sup3rS3cret" + "Passw0rd"
AWS = "AKIA" + "IOSFODNN7EXAMPLE"


class SecretCoverageTests(TempCase):
    FILES = {
        "nb.ipynb": json.dumps({"cells": [{"cell_type": "code", "source": [f'OPENAI_KEY = "{KEY}"']}]}),
        "terraform.tfvars": f'db_password = "{PW}"\n',
        "docker-compose.yml": "services:\n  db:\n    environment:\n      POSTGRES_PASSWORD: sup3rs3cretpass\n",
        "appsettings.json": json.dumps({"ConnectionStrings": {"Default": f"Server=db;User Id=sa;Password={PW};"}}),
        "config.yml": "password: hunter2hunter2\n",
        "app.py": 'API_TOKEN = os.environ.get("X", "hardcodedfallbackvalue123")\n',
        "secrets.properties": f"db.password={PW}\n",
    }

    def test_all_seven_blind_spots_now_detected_and_never_printed(self):
        d = self.proj(self.FILES)
        res = scan(d, "--only", "secrets")
        hit = {f["location"].split(":")[0].split("#")[0] for f in res["findings"]}
        for name in self.FILES:
            self.assertIn(name, hit, f"{name} was missed")
        out = run("scan_gaps.py", d, "--only", "secrets").stdout
        for v in (KEY, PW, "sup3rs3cretpass", "hunter2hunter2", "hardcodedfallbackvalue123"):
            self.assertNotIn(v, out)

    def test_notebook_output_leak_detected(self):
        nb = {"cells": [{"cell_type": "code", "source": ["print(key)"], "outputs": [{"output_type": "stream", "text": [KEY + "\n"]}]}]}
        res = scan(self.proj({"leak.ipynb": json.dumps(nb)}), "--only", "secrets")
        self.assertTrue(any("#output1" in f["location"] for f in res["findings"]))

    def test_underscore_prefixed_names_match(self):
        res = scan(self.proj({"a.py": f'db_password = "{PW}"\nmy_api_key = "{KEY}"\n'}), "--only", "secrets")
        self.assertEqual(len(res["findings"]), 2)


class PrecisionTests(TempCase):
    def test_benign_real_world_snippets_not_flagged(self):
        d = self.proj({
            "ssh.py": '_START = b"-----BEGIN OPENSSH PRIVATE KEY-----"\n',
            "oid.py": 'class O:\n    AUTHORITY_KEY_IDENTIFIER = "authorityKeyIdentifier"\n',
            "auth.py": "import hashlib\nh = hashlib.md5(x, usedforsecurity=False)\n",
            "cfg.py": '"""Example::\n\n    DEBUG = True\n    URL = \'http://img.website.com\'\n"""\n',
            "settings.yml": "token_url: https://api.myservice.io/oauth/token\nsecret_file: /etc/ssl/private/server.key\npassword_env: DB_PASSWORD\nclient_secret_name: my-secret-name\n",
        })
        bad = [f for f in scan(d, "--min-severity", "medium")["findings"] if f["category"] in ("secrets", "insecure")]
        self.assertEqual(bad, [])

    def test_positive_controls_still_flagged(self):
        d = self.proj({
            "k.py": 'PEM = "-----BEGIN RSA PRIVATE KEY-----\\n' + "A" * 60 + '"\n',
            "s.py": "DEBUG = True\nimport hashlib\nh = hashlib.md5(x)\n",
        })
        res = scan(d)
        self.assertTrue(has(res, "secrets", "private key (header plus key body)"))
        self.assertTrue(has(res, "insecure", "DEBUG = True"))
        self.assertTrue(has(res, "insecure", "weak hash"))

    def test_not_implemented_error_is_low_severity(self):
        d = self.proj({"base.py": "class A:\n    def run(self):\n        raise NotImplementedError\n"})
        self.assertEqual(scan(d, "--min-severity", "medium")["findings"], [])
        stubs = [f for f in scan(d)["findings"] if f["category"] == "stubs"]
        self.assertEqual([f["severity"] for f in stubs], ["low"])

    def test_real_stubs_keep_high_severity(self):
        d = self.proj({"a.js": "function g() { throw new Error('not implemented'); }\n"})
        self.assertEqual([f["severity"] for f in scan(d)["findings"] if f["category"] == "stubs"], ["high"])


class GeneratedFileTests(TempCase):
    def test_minified_and_generated_skipped_but_keys_still_checked(self):
        body = 'function a(b){var c=b.innerHTML="x";eval("1")}' * 3000
        d = self.proj({"static/vendor.min.js": body + f'var k="{AWS}";',
                       "gen.py": "# DO NOT EDIT: generated\neval(x)\n", "real.py": "eval(y)\n"})
        res = scan(d)
        locs = {f["location"].split(":")[0] for f in res["findings"] if f["category"] == "insecure"}
        self.assertEqual(locs, {"real.py"})
        self.assertTrue(has(res, "secrets", "AWS access key id"))
        self.assertEqual(res["meta"]["generated_files_skipped"], 2)


class CiModeTests(TempCase):
    def test_fail_on_exit_codes(self):
        bad = self.proj({"a.py": "eval(x)\n"})
        ok = self.proj({"a.py": "x = 1\n"})
        low = self.proj({"a.py": "def f():\n    raise NotImplementedError\n"})
        self.assertEqual(run("scan_gaps.py", bad, "--fail-on", "high", check=False).returncode, 1)
        self.assertEqual(run("scan_gaps.py", ok, "--fail-on", "high", check=False).returncode, 0)
        self.assertEqual(run("scan_gaps.py", low, "--fail-on", "high", check=False).returncode, 0)
        self.assertEqual(run("scan_gaps.py", low, "--fail-on", "low", check=False).returncode, 1)
        self.assertEqual(run("scan_gaps.py", bad, check=False).returncode, 0)

    def test_baseline_reports_only_new_leads(self):
        d = self.proj({"a.py": "eval(x)\n"})
        base = os.path.join(d, "..", os.path.basename(d) + ".base.json")
        run("scan_gaps.py", d, "--write-baseline", base)
        self.assertEqual(scan(d, "--baseline", base, "--only", "insecure")["findings"], [])
        with open(os.path.join(d, "b.py"), "w") as fh:
            fh.write("exec(y)\n")
        new = scan(d, "--baseline", base, "--only", "insecure")["findings"]
        self.assertEqual([f["location"] for f in new], ["b.py:1"])
        os.remove(base)

    def test_sarif_and_schema_version(self):
        d = self.proj({"a.py": "eval(x)\n"})
        sarif = json.loads(run("scan_gaps.py", d, "--sarif").stdout)
        self.assertEqual(sarif["version"], "2.1.0")
        res = sarif["runs"][0]["results"]
        self.assertTrue(res and res[0]["ruleId"] and res[0]["locations"][0]["physicalLocation"]["region"]["startLine"] == 1)
        self.assertEqual(scan(d)["schema_version"], 2)
        self.assertEqual(inventory(d)["schema_version"], 2)


class ScannerFlagTests(TempCase):
    def test_markdown_exclude_no_gitignore_no_git_duplicates(self):
        block = "\n".join(f"result_value_{i} = compute_something(argument_one, argument_two, {i})" for i in range(8)) + "\n"
        d = self.proj({"a.py": block, "b.py": block, "legacy/old.py": "eval(x)\n", "gen/out.py": "exec(y)\n", ".gitignore": "gen/\n"})
        self.assertIn("## ", run("scan_gaps.py", d, "--markdown").stdout)
        self.assertFalse(has(scan(d, "--exclude", "legacy"), "insecure", "legacy/old.py"))
        self.assertTrue(has(scan(d), "insecure", "legacy/old.py"))
        self.assertFalse(has(scan(d), "insecure", "gen/out.py"))
        self.assertTrue(has(scan(d, "--no-gitignore"), "insecure", "gen/out.py"))
        self.assertFalse(scan(d, "--no-git")["meta"]["git_used"])
        self.assertTrue(has(scan(d, "--duplicates"), "duplicates"))
        self.assertFalse(has(scan(d), "duplicates"))


class FrameworkRouteTests(TempCase):
    def check(self, files, expected, *args):
        r = routes(inventory(self.proj(files), *args))
        self.assertTrue(set(expected) <= r, f"missing {set(expected) - r}; got {r}")

    def test_nestjs_with_global_prefix(self):
        self.check({"src/cats.controller.ts": "@Controller('cats')\nexport class C {\n @Get() a() {}\n @Post() b() {}\n @Get(':id') c() {}\n}\n",
                    "src/main.ts": "app.setGlobalPrefix('api');\n"},
                   [("GET", "/api/cats"), ("POST", "/api/cats"), ("GET", "/api/cats/:id")])

    def test_axum_actix_rocket(self):
        self.check({"a.rs": 'fn app() -> Router { Router::new().route("/items", get(list).post(create)).route("/items/:id", get(show)) }\n'},
                   [("GET", "/items"), ("POST", "/items"), ("GET", "/items/:id")])
        self.check({"b.rs": '#[get("/pets")]\nasync fn a() {}\n#[post("/pets")]\nasync fn b() {}\n'}, [("GET", "/pets"), ("POST", "/pets")])
        self.check({"c.rs": 'App::new().service(web::resource("/u").route(web::get().to(g)).route(web::post().to(p)));\n'},
                   [("GET", "/u"), ("POST", "/u")])

    def test_ktor_nested_route(self):
        self.check({"R.kt": 'import io.ktor.server.routing.*\nfun m() { routing { get("/health") {}\n route("/items") {\n get {}\n post {}\n get("/{id}") {}\n } } }\n'},
                   [("GET", "/health"), ("GET", "/items"), ("POST", "/items"), ("GET", "/items/:id")])

    def test_phoenix_scope(self):
        self.check({"lib/router.ex": 'defmodule R do\n  use Phoenix.Router\n  scope "/api", W do\n    get "/items", I, :index\n    post "/items", I, :create\n  end\nend\n'},
                   [("GET", "/api/items"), ("POST", "/api/items")])

    def test_drf_register_and_include_prefix(self):
        self.check({"api/urls.py": "from rest_framework import routers\nfrom django.urls import path, include\nrouter = routers.DefaultRouter()\nrouter.register(r'items', ItemViewSet)\nurlpatterns = [path('api/', include(router.urls))]\n"},
                   [("ANY", "/api/items"), ("ANY", "/api/items/:id")])

    def test_flask_restful_with_prefix(self):
        self.check({"app.py": "from flask_restful import Api\napi = Api(app, prefix='/v1')\napi.add_resource(ItemList, '/items')\napi.add_resource(Item, '/items/<int:id>')\n"},
                   [("ANY", "/v1/items"), ("ANY", "/v1/items/:id")])

    def test_laravel_prefix_and_resource_only(self):
        self.check({"routes/api.php": "<?php\nRoute::prefix('api')->group(function () {\n  Route::get('/items', [I::class, 'index']);\n  Route::resource('notes', N::class)->only(['index', 'show']);\n});\n"},
                   [("GET", "/api/items"), ("GET", "/api/notes"), ("GET", "/api/notes/:id")])
        r = routes(inventory(self.proj({"routes/web.php": "<?php\nRoute::resource('notes', N::class)->only(['index']);\n"})))
        self.assertNotIn(("DELETE", "/notes/:id"), r)

    def test_rails_namespace_only_and_nesting(self):
        files = {"config/routes.rb": "Rails.application.routes.draw do\n  namespace :api do\n    resources :posts, only: [:index, :show] do\n      resources :comments\n    end\n  end\n  root 'home#index'\nend\n"}
        self.check(files, [("GET", "/api/posts"), ("GET", "/api/posts/:id"), ("GET", "/api/posts/:id/comments"), ("DELETE", "/api/posts/:id/comments/:id"), ("GET", "/")])
        r = routes(inventory(self.proj(files)))
        self.assertNotIn(("DELETE", "/api/posts/:id"), r)

    def test_aspnet_controller_and_minimal_api(self):
        self.check({"ItemsController.cs": 'using Microsoft.AspNetCore.Mvc;\n[Route("api/[controller]")]\npublic class ItemsController : ControllerBase {\n [HttpGet] public IActionResult L() => Ok();\n [HttpPost] public IActionResult C() => Ok();\n [HttpGet("{id}")] public IActionResult G(int id) => Ok();\n}\n'},
                   [("GET", "/api/items"), ("POST", "/api/items"), ("GET", "/api/items/:id")])
        self.check({"Program.cs": 'app.MapGet("/ping", () => "ok");\napp.MapPost("/things", () => 1);\n'}, [("GET", "/ping"), ("POST", "/things")])

    def test_next_pages_api_and_sinatra(self):
        self.check({"pages/api/items/[id].ts": "export default function handler(req, res) {}\n"}, [("ALL", "/api/items/:id")])
        self.check({"app.rb": "require 'sinatra'\nget '/hello' do\n 'hi'\nend\n"}, [("GET", "/hello")])


class InventoryWarningTests(TempCase):
    def test_framework_without_routes_warns(self):
        inv = inventory(self.proj({"package.json": '{"dependencies":{"@nestjs/core":"^10"}}', "src/a.ts": "export const x = 1;\n"}))
        self.assertTrue(any("NO routes were extracted" in w for w in inv["warnings"]))
        out = run("inventory.py", self.proj({"package.json": '{"dependencies":{"@nestjs/core":"^10"}}'})).stdout
        self.assertIn("WARNING", out)
        self.assertIn("not assessed", out)

    def test_unsupported_framework_warns_even_with_other_routes(self):
        inv = inventory(self.proj({"package.json": '{"dependencies":{"@hapi/hapi":"^21","express":"^4"}}',
                                   "a.js": "const express = require('express');\nconst app = express();\napp.get('/a', l);\n"}))
        self.assertTrue(any("does not support: hapi" in w for w in inv["warnings"]))

    def test_supported_framework_has_no_warning(self):
        inv = inventory(self.proj({"package.json": '{"dependencies":{"express":"^4"}}',
                                   "a.js": "const express = require('express');\nconst app = express();\napp.get('/a', l);\n"}))
        self.assertEqual(inv["warnings"], [])


class InventoryExtrasTests(TempCase):
    def test_ui_and_cli_gaps(self):
        d = self.proj({"page.html": "<form><input name=a></form>\n<form action='/x'></form>\n",
                       "Form.jsx": "export const F = () => <form onSubmit={go}></form>;\n",
                       "cli.py": "sub.add_parser('run')\nsub.add_parser('stop', help='stop it')\n"})
        gaps = inventory(d)["ui_cli_gaps"]
        locs = {g["location"] for g in gaps}
        self.assertEqual(locs, {"page.html:1", "cli.py:1"})

    def test_models_cli_jobs_extracted(self):
        d = self.proj({"m.py": "class User(db.Model):\n    pass\n", "cli.py": "sub.add_parser('run', help='x')\n",
                       "t.py": "@celery.task\ndef job(): ...\n", "S.java": "class S { @Scheduled(cron = \"0 0 * * * *\") void run() {} }\n"})
        inv = inventory(d)
        self.assertIn("User", [m["name"] for m in inv["models"]])
        self.assertIn("run", [c["name"] for c in inv["cli_commands"]])
        self.assertTrue({"Celery task", "Spring @Scheduled"} <= {j["kind"] for j in inv["background_jobs"]})

    def test_make_report_from_json_inputs(self):
        d = self.proj({"a.py": "eval(x)\n", "package.json": '{"dependencies":{"@hapi/hapi":"1"}}'})
        s_path, i_path = os.path.join(d, "s.json"), os.path.join(d, "i.json")
        with open(s_path, "w") as fh:
            fh.write(run("scan_gaps.py", d, "--json").stdout)
        with open(i_path, "w") as fh:
            fh.write(run("inventory.py", d, "--json").stdout)
        out = run("make_report.py", "--scan", s_path, "--inventory", i_path).stdout
        self.assertIn("Inventory warning", out)
        self.assertIn("UNVERIFIED", out)


class DocQualityTests(unittest.TestCase):
    def test_description_fits_limit(self):
        text = (ROOT / "SKILL.md").read_text()
        desc = re.search(r"^description: (.*)$", text, re.M).group(1)
        self.assertLessEqual(len(desc), 1000, f"description is {len(desc)} chars")

    def test_every_script_flag_is_documented(self):
        ref = (ROOT / "references" / "script-reference.md").read_text()
        missing = []
        for script in ("scan_gaps.py", "inventory.py", "make_report.py"):
            for flag in re.findall(r'add_argument\(\s*"(--[a-z-]+)"', (SCRIPTS / script).read_text()):
                if flag not in ref:
                    missing.append((script, flag))
        self.assertEqual(missing, [])

    def test_skill_md_mentions_ci_and_warnings(self):
        text = (ROOT / "SKILL.md").read_text()
        for needle in ("--fail-on", "--baseline", "WARNING", "Delivery"):
            self.assertIn(needle, text)

    def test_evals_have_required_files(self):
        if not (ROOT / "evals").is_dir():
            self.skipTest("evals/ is not shipped in the packaged skill")
        for case in (ROOT / "evals").iterdir():
            if case.is_dir():
                for f in ("prompt.md", "case.yaml"):
                    self.assertTrue((case / f).exists(), f"{case.name}/{f}")
                self.assertTrue(list((case / "graders").glob("*.md")), f"{case.name} has no graders")


if __name__ == "__main__":
    unittest.main()
