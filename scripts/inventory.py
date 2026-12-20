#!/usr/bin/env python3
# gapfinder: ignore-file
"""inventory.py - map what a project HAS, then flag missing counterparts.

Extracts routes/endpoints (with mount prefixes resolved for Express, Flask blueprints,
FastAPI routers, Django include(), Spring class prefixes, and Go groups), data models,
CLI commands, background jobs, and UI files. Then it runs "other half" checks
(POST /items but no DELETE /items/:id; login but no logout) and compares routes with
OpenAPI specs, GraphQL schemas, and .proto services when present.

Heuristic and regex based. Treat results as leads; verify in code.

Usage:
    python3 inventory.py PATH [--json] [--exclude a,b] [--no-gitignore]
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import FILE_IGNORE, IgnoreRules, LineIndex, is_test_path, read_text, walk  # noqa: E402
from scan_gaps import is_generated  # noqa: E402

SRC_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".go", ".rs", ".java",
           ".kt", ".rb", ".php", ".cs", ".prisma", ".ex", ".exs"}
SPEC_EXT = {".json", ".yml", ".yaml", ".graphql", ".gql", ".graphqls", ".proto"}
VERBS = ("get", "post", "put", "patch", "delete", "head", "options")
TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
PARAM_RE = re.compile(r"(:\w+|\{[^}]+\}|<[^>]+>|\[\.{0,3}\w+\]|\$\{[^}]+\})")

EXPRESS_LIKE = re.compile(
    r"require\(\s*['\"](?:express|fastify|koa|koa-router|@koa/router|hono|restify|@hapi/hapi|polka|connect)['\"]\)"
    r"|from\s+['\"](?:express|fastify|koa|koa-router|@koa/router|hono|restify|@hapi/hapi|polka)['\"]|Router\s*\(")
NODE_OWNERS = {"app", "router", "server", "fastify", "route", "routes"}
NODE_BLACKLIST = {"axios", "http", "https", "request", "supertest", "superagent", "client", "cache", "map", "params",
                  "headers", "req", "res", "ctx", "redis", "store", "session", "storage", "localstorage",
                  "sessionstorage", "searchparams", "formdata", "form", "config", "settings", "got", "ky", "this",
                  "$http", "cookies", "env"}
NODE_VERB = re.compile(r"\b(\w+)\s*\.\s*(get|post|put|patch|delete|all)\(\s*['\"`](/[^'\"`]*)['\"`]")
NODE_ROUTE_CALL = re.compile(r"\b(\w+)\s*\.\s*route\(\s*['\"`]([^'\"`]+)['\"`]\s*\)")
CHAIN_METHOD = re.compile(r"\s*\.\s*(get|post|put|patch|delete|all|options|head)\s*\(")
NODE_MOUNT = re.compile(
    r"\b(\w+)\s*\.\s*use\(\s*['\"`]([^'\"`]*)['\"`]\s*,\s*(?:[\w.]+\s*,\s*)*(require\(\s*['\"][^'\"]+['\"]\s*\)|[\w.]+)\s*\)")
JS_IMPORT_REQ = re.compile(r"(?:const|let|var)\s+(\w+)\s*=\s*require\(\s*['\"]([^'\"]+)['\"]\s*\)")
JS_IMPORT_DESTR = re.compile(r"(?:const|let|var)\s*\{([^}]+)\}\s*=\s*require\(\s*['\"]([^'\"]+)['\"]\s*\)")
JS_IMPORT_FROM = re.compile(r"import\s+(\w+)\s+from\s+['\"]([^'\"]+)['\"]")
JS_IMPORT_NAMED = re.compile(r"import\s*\{([^}]+)\}\s*from\s+['\"]([^'\"]+)['\"]")
PY_FROM_IMPORT = re.compile(r"^\s*from\s+([\w.]+)\s+import\s+(.+)$", re.M)
FLASK_ROUTE = re.compile(r"@(\w+)\.route\(\s*['\"]([^'\"]*)['\"]([^)]*)\)")
PY_DECORATOR = re.compile(r"@(\w+)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]*)['\"]")
BLUEPRINT = re.compile(r"(\w+)\s*=\s*Blueprint\(([^)]*)\)")
API_ROUTER = re.compile(r"(\w+)\s*=\s*APIRouter\(([^)]*)\)")
REGISTER_BP = re.compile(r"\.register_blueprint\(\s*([\w.]+)\s*(?:,([^)]*))?\)")
INCLUDE_ROUTER = re.compile(r"\.include_router\(\s*([\w.]+)\s*(?:,([^)]*))?\)")
URL_PREFIX = re.compile(r"(?:url_)?prefix\s*=\s*['\"]([^'\"]*)['\"]")
DJANGO_PATH = re.compile(r"\b(?:re_)?path\(\s*r?['\"]([^'\"]*)['\"]")
DJANGO_INCLUDE = re.compile(r"\b(?:re_)?path\(\s*r?['\"]([^'\"]*)['\"]\s*,\s*include\(\s*['\"]([\w.]+)['\"]")
LARAVEL = re.compile(r"Route::(get|post|put|patch|delete|resource|apiResource)\(\s*['\"]([^'\"]+)['\"]")
SPRING_CLASS = re.compile(r"@RequestMapping\(\s*(?:(?:value|path)\s*=\s*)?['\"]([^'\"]*)['\"]")
SPRING_METHOD = re.compile(r"@(Get|Post|Put|Patch|Delete)Mapping(?:\(\s*(?:(?:value|path)\s*=\s*)?['\"]([^'\"]*)['\"])?")
GO_VERB = re.compile(r"\b(\w+)\.(GET|POST|PUT|PATCH|DELETE|Get|Post|Put|Patch|Delete)\(\s*\"([^\"]+)\"")
GO_GROUP = re.compile(r"(\w+)\s*:?=\s*(\w+)\.Group\(\s*\"([^\"]*)\"")
GO_HANDLE = re.compile(r"\.(?:HandleFunc|Handle)\(\s*\"([^\"]+)\"")
DOTNET = re.compile(r"\.Map(Get|Post|Put|Patch|Delete)\(\s*\"([^\"]+)\"")
RAILS_VERB = re.compile(r"^\s*(get|post|put|patch|delete)\s+['\"]([^'\"]+)['\"]", re.M)
RAILS_RES = re.compile(r"^\s*resources?\s+:(\w+)", re.M)
NEXT_APP = re.compile(r"^(?:src/)?app/(.*)/route\.(?:t|j)sx?$")
NEXT_PAGES_API = re.compile(r"^(?:src/)?pages/api/(.*)\.(?:t|j)sx?$")
NEXT_PAGE = re.compile(r"^(?:src/)?(?:app/(.*)/page|pages/(.*))\.(?:t|j)sx?$")
FRONT_CALL = re.compile(r"(?:fetch|axios(?:\.(?:get|post|put|patch|delete))?|\$http\.\w+|useSWR|useQuery)\(\s*[`'\"](/[^`'\"\s]*)")

MODEL_PATTERNS = [
    (re.compile(r"class\s+(\w+)\((?:[\w.]*db\.Model|[\w.]*Base|[\w.]*models\.Model|[\w.]*SQLModel[^)]*)\)"), "ORM model"),
    (re.compile(r"mongoose\.model\(\s*['\"](\w+)['\"]"), "Mongoose model"),
    (re.compile(r"^\s*model\s+(\w+)\s*\{", re.M), "Prisma model"),
    (re.compile(r"@Entity\([^)]*\)\s*(?:export\s+)?class\s+(\w+)"), "TypeORM/JPA entity"),
    (re.compile(r"class\s+(\w+)\s+extends\s+(?:Model|ApplicationRecord|Eloquent)"), "Rails/Laravel model"),
    (re.compile(r"sequelize\.define\(\s*['\"](\w+)['\"]"), "Sequelize model"),
]
CLI_PATTERNS = [
    re.compile(r"add_parser\(\s*['\"]([\w-]+)['\"]"),
    re.compile(r"@(?:\w+\.)?command\(\s*(?:name\s*=\s*)?['\"]([\w-]+)['\"]"),
    re.compile(r"\.command\(\s*['\"]([\w:<>\[\] -]+)['\"]"),
    re.compile(r"Use:\s*\"([\w-]+)"),
]
JOB_PATTERNS = [
    (re.compile(r"@(?:\w+\.)?(?:task|shared_task)\b"), "Celery task"),
    (re.compile(r"cron\.schedule\(|schedule\.scheduleJob\(|new CronJob\("), "cron schedule"),
    (re.compile(r"@Scheduled\("), "Spring @Scheduled"),
    (re.compile(r"new Queue\(|new Worker\(|BullMQ"), "queue/worker"),
    (re.compile(r"setInterval\("), "setInterval timer"),
]
AUTH_WORDS = re.compile(r"(?i)passport|jwt|jsonwebtoken|login_required|@login|authenticate|authorize|isAuthenticated|requireAuth|verifyToken|next-auth|getServerSession|permission|Depends\(get_current|@PreAuthorize|\[Authorize\]|auth_required|before_action :authenticate|middleware\(['\"]auth|OAuth2PasswordBearer|HTTPBearer|clerk|auth0|supabase\.auth")
HEALTH_RE = re.compile(r"(?i)/(health|healthz|ready|readiness|live|liveness|status|ping)\b")


def norm_path(p):
    p = (p or "").strip()
    if not p.startswith("/"):
        p = "/" + p
    p = PARAM_RE.sub(":id", p)
    p = re.sub(r"/+", "/", p)
    return p.rstrip("/") if len(p) > 1 else p


def join(a, b):
    return (a or "").rstrip("/") + "/" + (b or "").lstrip("/")


def stem_of(path_like):
    base = os.path.basename(path_like.rstrip("/"))
    return os.path.splitext(base)[0] or base


def parse_chain(text, pos):
    """Return HTTP methods chained after `.route('/x')` starting at pos (balanced-paren scan)."""
    methods, i, n = [], pos, len(text)
    while True:
        m = CHAIN_METHOD.match(text, i)
        if not m:
            break
        methods.append(m.group(1).upper())
        depth, j = 1, m.end()
        while j < n and depth > 0:
            c = text[j]
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
            j += 1
        i = j
        if i - pos > 20000:
            break
    return methods


class Ctx:
    def __init__(self):
        self.unresolved = []   # route prefixes the extractor could not resolve
        self.routes = []       # dicts: method, path, rel, line, owner, nest
        self.mounts = []       # dicts: from_rel, from_owner, prefix, target_stem, target_var, target_suffix
        self.own_prefix = {}   # (rel, var) -> prefix
        self.parent = {}       # (rel, var) -> parent var (Go groups)
        self.global_prefix = ""  # NestJS setGlobalPrefix

    def add_route(self, method, path, rel, line, owner=None, nest=False):
        self.routes.append({"method": method.upper(), "path": path, "rel": rel, "line": line, "owner": owner, "nest": nest})


def import_map(text, ext):
    """local name -> (module stem, original name or None)"""
    m = {}
    if ext in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"):
        for name, mod in JS_IMPORT_REQ.findall(text) + JS_IMPORT_FROM.findall(text):
            m[name] = (stem_of(mod), None)
        for names, mod in JS_IMPORT_DESTR.findall(text) + JS_IMPORT_NAMED.findall(text):
            for part in names.split(","):
                part = part.strip()
                if not part:
                    continue
                orig, _, alias = part.partition(" as ") if " as " in part else (part.split(":")[0].strip(), "", part.split(":")[-1].strip())
                m[(alias or orig).strip()] = (stem_of(mod), orig.strip())
    elif ext == ".py":
        for mod, names in PY_FROM_IMPORT.findall(text):
            for part in names.split(","):
                part = part.strip().strip("()")
                if not part:
                    continue
                orig, _, alias = part.partition(" as ")
                m[(alias or orig).strip()] = (mod.split(".")[-1], orig.strip())
    return m


def resolve_target(expr, imports):
    """Return (target_stem, target_var) for a mounted router expression."""
    expr = expr.strip()
    rq = re.match(r"require\(\s*['\"]([^'\"]+)['\"]\s*\)", expr)
    if rq:
        return stem_of(rq.group(1)), None
    parts = expr.split(".")
    if len(parts) > 1 and parts[0] in imports:
        return parts[0], parts[-1]
    name = parts[-1]
    if name in imports:
        stem, orig = imports[name]
        return stem, orig
    return None, name


def extract_file(ctx, rel, ext, text):
    li = LineIndex(text)
    imports = import_map(text, ext)

    def ln(pos):
        return li.line_no(pos)

    # ---- Next.js file-system routes ----
    m = NEXT_APP.match(rel)
    if m:
        path = "/" + re.sub(r"\([^)]*\)/?", "", m.group(1))
        methods = re.findall(r"export\s+(?:async\s+)?(?:function|const)\s+(GET|POST|PUT|PATCH|DELETE)\b", text)
        for me in methods or ["ALL"]:
            ctx.add_route(me, path, rel, 1)
    m = NEXT_PAGES_API.match(rel)
    if m:
        ctx.add_route("ALL", "/api/" + re.sub(r"/index$", "", m.group(1)), rel, 1)

    # ---- JS / TS (Express, Fastify, Koa, Hono) ----
    if ext in (".js", ".ts", ".mjs", ".cjs") and any(k in text for k in (".get(", ".post(", ".put(", ".patch(", ".delete(", ".all(", ".route(", ".use(")):
        express_like = bool(EXPRESS_LIKE.search(text))

        def owner_ok(o):
            lo = o.lower()
            if lo in NODE_BLACKLIST:
                return False
            return express_like or lo in NODE_OWNERS or lo.endswith(("router", "routes"))

        for m in NODE_VERB.finditer(text):
            if owner_ok(m.group(1)):
                ctx.add_route(m.group(2), m.group(3), rel, ln(m.start()), m.group(1))
        for m in NODE_ROUTE_CALL.finditer(text):
            if not owner_ok(m.group(1)):
                continue
            for me in parse_chain(text, m.end()):
                ctx.add_route(me, m.group(2), rel, ln(m.start()), m.group(1))
        for m in NODE_MOUNT.finditer(text):
            tstem, tvar = resolve_target(m.group(3), imports)
            if tstem is None and tvar is None:
                continue
            ctx.mounts.append({"from_rel": rel, "from_owner": m.group(1), "prefix": m.group(2),
                               "target_stem": tstem, "target_var": tvar, "target_suffix": None})

    # ---- Python (Flask, FastAPI, Quart, Django) ----
    if ext == ".py":
        for m in BLUEPRINT.finditer(text):
            pm = URL_PREFIX.search(m.group(2))
            ctx.own_prefix[(rel, m.group(1))] = pm.group(1) if pm else ""
        for m in API_ROUTER.finditer(text):
            pm = URL_PREFIX.search(m.group(2))
            ctx.own_prefix[(rel, m.group(1))] = pm.group(1) if pm else ""
        for m in FLASK_ROUTE.finditer(text):
            meths = re.findall(r"['\"](\w+)['\"]", (re.search(r"methods\s*=\s*\[([^\]]*)\]", m.group(3)) or [None, ""])[1]) or ["GET"]
            for me in meths:
                ctx.add_route(me, m.group(2), rel, ln(m.start()), m.group(1))
        for m in PY_DECORATOR.finditer(text):
            ctx.add_route(m.group(2), m.group(3), rel, ln(m.start()), m.group(1))
        for pat, additive in ((REGISTER_BP, False), (INCLUDE_ROUTER, True)):
            for m in pat.finditer(text):
                tstem, tvar = resolve_target(m.group(1), imports)
                pm = URL_PREFIX.search(m.group(2) or "")
                ctx.mounts.append({"from_rel": rel, "from_owner": None, "prefix": pm.group(1) if pm else None,
                                   "target_stem": tstem, "target_var": tvar, "target_suffix": None,
                                   "additive": additive})
        inc_spans = set()
        for m in DJANGO_INCLUDE.finditer(text):
            inc_spans.add(m.start())
            ctx.mounts.append({"from_rel": rel, "from_owner": None, "prefix": m.group(1), "target_stem": None,
                               "target_var": None, "target_suffix": m.group(2).replace(".", "/") + ".py"})
        for m in DJANGO_PATH.finditer(text):
            if m.start() in inc_spans or "include(" in text[m.end(): m.end() + 40]:
                continue
            ctx.add_route("ANY", m.group(1), rel, ln(m.start()), None)

    # ---- PHP / Laravel ----
    if ext == ".php":
        extract_laravel(ctx, rel, text, li)

    # ---- Java / Kotlin (Spring) ----
    if ext in (".java", ".kt"):
        cm = SPRING_CLASS.search(text)
        prefix = cm.group(1) if cm else ""
        for m in SPRING_METHOD.finditer(text):
            ctx.add_route(m.group(1), join(prefix, m.group(2) or ""), rel, ln(m.start()))

    # ---- Go (gin/echo/chi/net-http) ----
    if ext == ".go":
        for m in GO_GROUP.finditer(text):
            ctx.own_prefix[(rel, m.group(1))] = m.group(3)
            ctx.parent[(rel, m.group(1))] = m.group(2)
        for m in GO_VERB.finditer(text):
            ctx.add_route(m.group(2), m.group(3), rel, ln(m.start()), m.group(1))
        for m in GO_HANDLE.finditer(text):
            pat = m.group(1)
            mm = re.match(r"^(GET|POST|PUT|PATCH|DELETE)\s+(/.*)$", pat)
            ctx.add_route(mm.group(1) if mm else "ANY", mm.group(2) if mm else pat, rel, ln(m.start()))

    # ---- C# minimal APIs ----
    if ext == ".cs":
        for m in DOTNET.finditer(text):
            ctx.add_route(m.group(1), m.group(2), rel, ln(m.start()))

    # ---- Ruby (Rails / Sinatra) ----
    if ext == ".rb":
        extract_rails(ctx, rel, text)

    # ---- other frameworks ----
    if ext in (".ts", ".js", ".mjs", ".cjs"):
        extract_nest(ctx, rel, text, li)
    if ext == ".rs":
        extract_rust(ctx, rel, text, li)
    if ext == ".kt":
        extract_ktor(ctx, rel, text, li)
    if ext in (".ex", ".exs"):
        extract_phoenix(ctx, rel, text)
    if ext == ".py":
        extract_python_extra(ctx, rel, text, li)
    if ext == ".cs":
        extract_aspnet(ctx, rel, text, li)


# ------------------------- extra framework extractors -------------------------
RAILS_ACTIONS = ["index", "create", "show", "update", "destroy"]
LARAVEL_ACTIONS = ["index", "store", "show", "update", "destroy"]
ACTION_ROUTES = {"index": [("GET", "")], "create": [("POST", "")], "store": [("POST", "")], "show": [("GET", "/:id")],
                 "update": [("PUT", "/:id"), ("PATCH", "/:id")], "destroy": [("DELETE", "/:id")],
                 "delete": [("DELETE", "/:id")]}


def crud_routes(base, actions, only=None, except_=None):
    """(method, path) pairs for a resource, honoring only/except lists."""
    acts = [a for a in actions if (only is None or a in only) and not (except_ and a in except_)]
    out = []
    for a in acts:
        for me, suf in ACTION_ROUTES[a]:
            out.append((me, base + suf))
    return out


def names_in(text, key):
    m = re.search(key + r"\s*(?:=>|:)?\s*[\[(]([^\])]*)[\])]", text)
    return None if not m else set(re.findall(r"[:'\"](\w+)", m.group(1)))


def span_end(text, open_idx, limit=300):
    j = text.find("{", open_idx)
    if j == -1 or j - open_idx > limit:
        return None
    depth = 0
    for k in range(j, len(text)):
        c = text[k]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return (j, k)
    return None


def extract_laravel(ctx, rel, text, li):
    spans = []
    for pat in (re.compile(r"prefix\(\s*['\"]([^'\"]*)['\"]\s*\)"), re.compile(r"['\"]prefix['\"]\s*=>\s*['\"]([^'\"]*)['\"]")):
        for m in pat.finditer(text):
            se = span_end(text, m.end())
            if se:
                spans.append((se[0], se[1], m.group(1)))
    spans.sort()

    def prefix_at(pos):
        out = ""
        for st, en, pf in spans:
            if st <= pos <= en:
                out = join(out, pf)
        return out

    for m in LARAVEL.finditer(text):
        base = join(prefix_at(m.start()), m.group(2))
        if m.group(1) in ("resource", "apiResource"):
            tail = text[m.end(): m.end() + 160].split(";")[0]
            only, exc = names_in(tail, "only"), names_in(tail, "except")
            for me, path in crud_routes(norm_path(base), LARAVEL_ACTIONS, only, exc):
                ctx.add_route(me, path, rel, li.line_no(m.start()))
        else:
            ctx.add_route(m.group(1), base, rel, li.line_no(m.start()))


def extract_rails(ctx, rel, text):
    stack = []   # (indent, child prefix)
    for i, line in enumerate(text.splitlines(), 1):
        st = line.strip()
        if not st or st.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if re.match(r"end\b", st):
            if stack and stack[-1][0] == indent:
                stack.pop()
            continue
        prefix = ""
        for _, pf in stack:
            prefix = join(prefix, pf)
        opens = bool(re.search(r"\bdo(\s*\|[^|]*\|)?\s*$", st))
        m = re.match(r"namespace\s+[:'\"](\w+)", st)
        if m:
            if opens:
                stack.append((indent, "/" + m.group(1)))
            continue
        m = re.match(r"scope\s+(?:path:\s*)?[:'\"]/?([\w\-/]+)", st)
        if m:
            if opens:
                stack.append((indent, "/" + m.group(1)))
            continue
        m = re.match(r"resources\s+:(\w+)(.*)", st)
        if m:
            base = join(prefix, "/" + m.group(1))
            rest = m.group(2)
            for me, path in crud_routes(base, RAILS_ACTIONS, names_in(rest, "only"), names_in(rest, "except")):
                ctx.add_route(me, path, rel, i)
            if opens:
                stack.append((indent, "/" + m.group(1) + "/:id"))
            continue
        m = RAILS_VERB.match(line)
        if m:
            ctx.add_route(m.group(1), join(prefix, m.group(2)), rel, i)
            continue
        if re.match(r"root\s", st):
            ctx.add_route("GET", join(prefix, "/"), rel, i)
            continue
        if opens:
            stack.append((indent, ""))


def extract_nest(ctx, rel, text, li):
    if "@Controller" not in text and "setGlobalPrefix" not in text:
        return
    gm = re.search(r"setGlobalPrefix\(\s*['\"]([^'\"]*)['\"]", text)
    if gm:
        ctx.global_prefix = gm.group(1)
    heads = list(re.finditer(r"@Controller\(\s*(?:\{[^}]*?path\s*:\s*)?(?:['\"]([^'\"]*)['\"])?", text))
    for idx, h in enumerate(heads):
        end = heads[idx + 1].start() if idx + 1 < len(heads) else len(text)
        prefix = h.group(1) or ""
        for m in re.finditer(r"@(Get|Post|Put|Patch|Delete|All)\(\s*(?:['\"]([^'\"]*)['\"])?\s*\)", text[h.start():end]):
            ctx.add_route(m.group(1), join(prefix, m.group(2) or ""), rel, li.line_no(h.start() + m.start()), nest=True)


def _close_idx(text, start, stop_on_negative=False):
    """Index just after the paren that closes a group whose '(' precedes `start`."""
    depth, j = 1 if not stop_on_negative else 0, start
    while j < len(text):
        c = text[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth <= (0 if not stop_on_negative else -1):
                return j + 1
        j += 1
    return j


def rust_prefix_spans(ctx, rel, text, li):
    """axum .nest("/p", ...) and actix web::scope("/p") prefixes, as (start, end, prefix) spans."""
    spans = []
    for m in re.finditer(r"\.(?:nest|nest_service)\(\s*(?:\"([^\"]*)\"|([^,)]+))\s*,", text):
        if m.group(1) is None:
            ctx.unresolved.append(f"{rel}:{li.line_no(m.start())} (.nest with a non-literal prefix)")
            continue
        spans.append((m.end(), _close_idx(text, m.end()), m.group(1)))
    for m in re.finditer(r"web::scope\(\s*(?:\"([^\"]*)\"|([^)]+))\s*\)", text):
        if m.group(1) is None:
            ctx.unresolved.append(f"{rel}:{li.line_no(m.start())} (web::scope with a non-literal prefix)")
            continue
        spans.append((m.end(), _close_idx(text, m.end(), stop_on_negative=True), m.group(1)))
    return sorted(spans)


def rust_prefix_at(spans, pos):
    path = ""
    for start, end, prefix in spans:      # outer spans start first
        if start <= pos < end:
            path = join(path, prefix)
    return path


def extract_rust(ctx, rel, text, li):
    spans = rust_prefix_spans(ctx, rel, text, li)
    for m in re.finditer(r"\.route\(\s*\"([^\"]+)\"\s*,", text):          # axum
        j = _close_idx(text, m.end())
        full = join(rust_prefix_at(spans, m.start()), m.group(1))
        for me in re.findall(r"\b(get|post|put|patch|delete)\s*\(", text[m.end(): j]):
            ctx.add_route(me, full, rel, li.line_no(m.start()))
    for m in re.finditer(r"#\[(get|post|put|patch|delete)\(\s*\"([^\"]+)\"", text):   # actix / rocket
        ctx.add_route(m.group(1), m.group(2), rel, li.line_no(m.start()))
    for m in re.finditer(r"web::resource\(\s*\"([^\"]+)\"\s*\)", text):             # actix resource
        tail = text[m.end(): m.end() + 400].split("web::resource")[0]
        full = join(rust_prefix_at(spans, m.start()), m.group(1))
        for me in re.findall(r"web::(get|post|put|patch|delete)\(\)", tail):
            ctx.add_route(me, full, rel, li.line_no(m.start()))


def extract_ktor(ctx, rel, text, li):
    if "io.ktor" not in text:
        return
    spans = []
    for m in re.finditer(r"\broute\(\s*\"([^\"]*)\"\s*\)\s*\{", text):
        se = span_end(text, m.start())
        if se:
            spans.append((se[0], se[1], m.group(1)))

    def prefix_at(pos):
        out = ""
        for st, en, pf in sorted(spans):
            if st <= pos <= en:
                out = join(out, pf)
        return out, any(st <= pos <= en for st, en, _ in spans)

    for m in re.finditer(r"\b(get|post|put|patch|delete)\s*(?:\(\s*\"([^\"]*)\"\s*\))?\s*\{", text):
        pf, inside = prefix_at(m.start())
        if m.group(2) is None and not inside:
            continue
        ctx.add_route(m.group(1), join(pf, m.group(2) or ""), rel, li.line_no(m.start()))


def extract_phoenix(ctx, rel, text):
    if "Phoenix.Router" not in text and not rel.endswith("router.ex"):
        return
    stack = []
    for i, line in enumerate(text.splitlines(), 1):
        st = line.strip()
        if not st or st.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if re.match(r"end\b", st):
            if stack and stack[-1][0] == indent:
                stack.pop()
            continue
        prefix = ""
        for _, pf in stack:
            prefix = join(prefix, pf)
        m = re.match(r'scope\s+"([^"]*)"', st)
        if m and st.endswith("do"):
            stack.append((indent, m.group(1)))
            continue
        m = re.match(r'(get|post|put|patch|delete)\s+"([^"]+)"', st)
        if m:
            ctx.add_route(m.group(1), join(prefix, m.group(2)), rel, i)
            continue
        m = re.match(r'resources\s+"([^"]+)"(.*)', st)
        if m:
            rest = m.group(2)
            for me, path in crud_routes(join(prefix, m.group(1)), ["index", "create", "show", "update", "delete"],
                                        names_in(rest, "only"), names_in(rest, "except")):
                ctx.add_route(me, path, rel, i)
            if st.endswith("do"):
                stack.append((indent, m.group(1) + "/:id"))
            continue
        if re.search(r"\bdo\s*$", st):
            stack.append((indent, ""))


def extract_python_extra(ctx, rel, text, li):
    # Django REST Framework routers
    for m in re.finditer(r"(\w+)\.register\(\s*r?['\"]\^?([^'\"$]+)\$?['\"]", text):
        base = "/" + m.group(2).strip("/")
        ctx.add_route("ANY", base, rel, li.line_no(m.start()), m.group(1))
        ctx.add_route("ANY", base + "/:id", rel, li.line_no(m.start()), m.group(1))
    for m in re.finditer(r"\bpath\(\s*r?['\"]([^'\"]*)['\"]\s*,\s*include\(\s*(\w+)\.urls", text):
        ctx.mounts.append({"from_rel": rel, "from_owner": None, "prefix": m.group(1), "target_stem": None,
                           "target_var": m.group(2), "target_suffix": None})
    # Flask-RESTful / Flask-RESTX
    if "flask_restful" in text or "flask_restx" in text:
        for m in re.finditer(r"(\w+)\s*=\s*Api\(([^)]*)\)", text):
            pm = URL_PREFIX.search(m.group(2))
            ctx.own_prefix[(rel, m.group(1))] = pm.group(1) if pm else ""
        for m in re.finditer(r"(\w+)\.add_resource\(\s*\w+\s*,\s*((?:['\"][^'\"]+['\"]\s*,?\s*)+)", text):
            for path in re.findall(r"['\"]([^'\"]+)['\"]", m.group(2)):
                ctx.add_route("ANY", path, rel, li.line_no(m.start()), m.group(1))


def extract_aspnet(ctx, rel, text, li):
    classes = list(re.finditer(r"class\s+(\w+?)Controller\b", text))
    for idx, c in enumerate(classes):
        end = classes[idx + 1].start() if idx + 1 < len(classes) else len(text)
        before = text[max(0, c.start() - 300): c.start()]
        rm = None
        for rm in re.finditer(r"\[Route\(\s*\"([^\"]*)\"\s*\)\]", before):
            pass
        prefix = (rm.group(1) if rm else "").replace("[controller]", c.group(1).lower())
        for m in re.finditer(r"\[Http(Get|Post|Put|Patch|Delete)(?:\(\s*\"([^\"]*)\"\s*\))?\]", text[c.start():end]):
            ctx.add_route(m.group(1), join(prefix, m.group(2) or ""), rel, li.line_no(c.start() + m.start()))


def own_prefix_full(ctx, rel, var, depth=0):
    if var is None or depth > 6:
        return ""
    p = ctx.own_prefix.get((rel, var), "")
    parent = ctx.parent.get((rel, var))
    if parent:
        return join(own_prefix_full(ctx, rel, parent, depth + 1), p)
    return p


def resolve_prefixes(ctx, rel, owner, depth=0):
    if depth > 5:
        return [""]
    stem = os.path.splitext(os.path.basename(rel))[0]
    results = []
    for m in ctx.mounts:
        if m["target_suffix"]:
            if not rel.endswith(m["target_suffix"]):
                continue
        elif m["target_stem"] is None:
            if not (m["from_rel"] == rel and m["target_var"] == owner and owner is not None):
                continue
        else:
            if m["target_stem"] != stem:
                continue
            if m["target_var"] and owner and m["target_var"] != owner:
                continue
        if m["from_rel"] == rel and m["from_owner"] == owner and owner is not None:
            continue
        own = own_prefix_full(ctx, rel, owner)
        if m.get("additive"):
            mine = join(m["prefix"] or "", own) if (m["prefix"] or own) else ""
        else:
            mine = m["prefix"] if m["prefix"] is not None else own
        for base in resolve_prefixes(ctx, m["from_rel"], m["from_owner"], depth + 1):
            results.append(join(base, mine))
    return results or [own_prefix_full(ctx, rel, owner)]


def finalize_routes(ctx):
    out, seen = [], set()
    for r in ctx.routes:
        prefixes = [ctx.global_prefix] if r.get("nest") else resolve_prefixes(ctx, r["rel"], r["owner"])
        for pre in prefixes:
            path = norm_path(join(pre, r["path"]))
            key = (r["method"], path)
            if key not in seen:
                seen.add(key)
                out.append((r["method"], path, f"{r['rel']}:{r['line']}"))
    return out


# ------------------------- API specs -------------------------
def parse_openapi(text, ext):
    """Return set of (METHOD, normalized path) from an OpenAPI/Swagger document."""
    found = set()
    data = None
    if ext == ".json":
        try:
            data = json.loads(text)
        except Exception:
            return found
    else:
        try:
            import yaml  # optional
            data = yaml.safe_load(text)
        except Exception:
            data = None
    if isinstance(data, dict):
        if "openapi" not in data and "swagger" not in data:
            return found
        for p, ops in (data.get("paths") or {}).items():
            if isinstance(ops, dict):
                for me in ops:
                    if me.lower() in VERBS:
                        found.add((me.upper(), norm_path(p)))
        return found
    if ext in (".yml", ".yaml") and re.search(r"^(openapi|swagger):", text, re.M):
        in_paths, path_indent, cur = False, None, None
        for line in text.splitlines():
            if re.match(r"^paths:\s*$", line):
                in_paths = True
                continue
            if in_paths and re.match(r"^\S", line):
                in_paths = False
            if not in_paths:
                continue
            pm = re.match(r"^(\s+)['\"]?(/[^'\":\s]*)['\"]?:\s*$", line)
            if pm and (path_indent is None or len(pm.group(1)) == path_indent):
                path_indent, cur = len(pm.group(1)), pm.group(2)
                continue
            mm = re.match(r"^(\s+)(get|post|put|patch|delete|head|options):\s*$", line)
            if mm and cur and path_indent is not None and len(mm.group(1)) > path_indent:
                found.add((mm.group(2).upper(), norm_path(cur)))
    return found


# keyword in manifest -> (display name, route extraction supported?)
BACKEND_SIGNS = [
    ("express", "Express", True), ("fastify", "Fastify", True), ("koa", "Koa", True), ("hono", "Hono", True),
    ("restify", "Restify", True), ("@nestjs/core", "NestJS", True), ('"next"', "Next.js", True),
    ("@hapi/hapi", "hapi", False), ("sails", "Sails", False), ("@adonisjs", "AdonisJS", False),
    ("@trpc/server", "tRPC", False), ("loopback", "LoopBack", False),
    ("flask", "Flask", True), ("fastapi", "FastAPI", True), ("django", "Django", True), ("quart", "Quart", True),
    ("sanic", "Sanic", False), ("tornado", "Tornado", False), ("aiohttp", "aiohttp", False), ("pyramid", "Pyramid", False),
    ("falcon", "Falcon", False), ("starlette", "Starlette", False), ("litestar", "Litestar", False), ("bottle", "Bottle", False),
    ("gin-gonic", "Gin", True), ("labstack/echo", "Echo", True), ("go-chi", "chi", True), ("gofiber", "Fiber", True),
    ("gorilla/mux", "gorilla/mux", False),
    ("axum", "axum", True), ("actix-web", "actix-web", True), ("rocket", "Rocket", True), ("warp", "warp", False),
    ("poem", "poem", False), ("tide", "tide", False),
    ("spring-boot", "Spring Boot", True), ("micronaut", "Micronaut", False), ("quarkus", "Quarkus", False),
    ("jersey", "Jersey/JAX-RS", False), ("io.ktor", "Ktor", True),
    ("laravel", "Laravel", True), ("symfony", "Symfony", False), ("slim/slim", "Slim", False),
    ("rails", "Rails", True), ("sinatra", "Sinatra", True), ("grape", "Grape", False), ("phoenix", "Phoenix", True),
]
# import statement -> display name (must match a BACKEND_SIGNS name); used when no manifest names the framework
IMPORT_SIGNS = [
    (re.compile(r"(?m)^\s*(?:from|import)\s+flask\b"), "Flask"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+fastapi\b"), "FastAPI"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+django\b"), "Django"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+quart\b"), "Quart"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+sanic\b"), "Sanic"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+tornado\b"), "Tornado"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+aiohttp\b"), "aiohttp"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+pyramid\b"), "Pyramid"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+falcon\b"), "Falcon"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+starlette\b"), "Starlette"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+litestar\b"), "Litestar"),
    (re.compile(r"(?m)^\s*(?:from|import)\s+bottle\b"), "Bottle"),
    (re.compile(r"""(?:from\s+|require\(\s*)['"]express['"]"""), "Express"),
    (re.compile(r"""(?:from\s+|require\(\s*)['"]fastify['"]"""), "Fastify"),
    (re.compile(r"""(?:from\s+|require\(\s*)['"]koa['"]"""), "Koa"),
    (re.compile(r"""(?:from\s+|require\(\s*)['"]hono['"]"""), "Hono"),
    (re.compile(r"""(?:from\s+|require\(\s*)['"]@hapi/hapi['"]"""), "hapi"),
    (re.compile(r"""(?:from\s+|require\(\s*)['"]@nestjs/core['"]"""), "NestJS"),
    (re.compile(r"(?m)^use\s+(?:axum|actix_web|rocket|warp|poem|tide)\b"), None),   # name resolved below
    (re.compile(r"(?m)^\s*\"github\.com/(?:gin-gonic/gin|labstack/echo|go-chi/chi|gofiber/fiber|gorilla/mux)"), None),
]
RUST_GO_NAMES = {"axum": "axum", "actix_web": "actix-web", "rocket": "Rocket", "warp": "warp", "poem": "poem", "tide": "tide",
                 "gin-gonic/gin": "Gin", "labstack/echo": "Echo", "go-chi/chi": "chi", "gofiber/fiber": "Fiber", "gorilla/mux": "gorilla/mux"}


def detect_backends_from_imports(text):
    """Frameworks named in import statements; a fallback for a missing or unusual manifest."""
    known = {name: ok for _, name, ok in BACKEND_SIGNS}
    found = {}
    for pat, name in IMPORT_SIGNS:
        m = pat.search(text)
        if not m:
            continue
        if name is None:
            hit = next((v for k, v in RUST_GO_NAMES.items() if k in m.group(0)), None)
            name = hit
        if name and name in known:
            found[name] = known[name]
    return found


MANIFEST_NAMES = {"package.json", "requirements.txt", "pyproject.toml", "Pipfile", "go.mod", "Cargo.toml", "pom.xml",
                  "build.gradle", "build.gradle.kts", "composer.json", "Gemfile", "mix.exs"}


def detect_backends(manifest_texts):
    blob = "\n".join(manifest_texts).lower()
    found = {}
    for key, name, ok in BACKEND_SIGNS:
        if key.lower() in blob and (key not in ("rails", "grape", "bottle", "tide", "warp", "poem") or re.search(r"\b" + re.escape(key) + r"\b", blob)):
            found[name] = ok
    return found


FORM_NO_HANDLER = re.compile(
    r"<form\b(?![^>]*(?:\baction\s*=|onSubmit|@submit|v-on:submit|on:submit|hx-(?:post|get|put)|data-netlify|netlify))[^>]*>", re.I)
ARGPARSE_NO_HELP = re.compile(r"add_parser\(\s*['\"][\w-]+['\"]\s*\)")


def parse_graphql(text):
    fields = set()
    for m in re.finditer(r"\btype\s+(?:Query|Mutation|Subscription)\s*\{([^}]*)\}", text):
        for fm in re.finditer(r"^\s*(\w+)\s*[(:]", m.group(1), re.M):
            fields.add(fm.group(1))
    return fields


def parse_proto(text):
    return set(re.findall(r"\brpc\s+(\w+)\s*\(", text))


def path_match(a, b):
    """Loose match for spec path vs code path (allows base-path prefixes)."""
    return a == b or a.endswith(b) or b.endswith(a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--exclude", default="")
    ap.add_argument("--no-gitignore", action="store_true")
    args = ap.parse_args()
    path = os.path.abspath(args.path)
    only_file = None
    if os.path.isfile(path):
        only_file, root = path, os.path.dirname(path)
    elif os.path.isdir(path):
        root = path
    else:
        print(f"error: {path} does not exist", file=sys.stderr)
        sys.exit(2)
    extra = [x.strip().strip("/") for x in args.exclude.split(",") if x.strip()]
    rules = IgnoreRules(root, use_gitignore=not args.no_gitignore)

    ctx = Ctx()
    models, cli_cmds, jobs, front_calls, pages = [], [], [], [], []
    test_text, src_text, spec_files = [], [], []
    has_auth = False

    manifest_texts, ui_gaps, aspnet, import_backends = [], [], False, {}
    has_validation = has_ratelimit = has_signature = False
    VALIDATION_RE = re.compile(r"zod|joi|yup|pydantic|marshmallow|class-validator|express-validator|ajv|validator|serializers|FormRequest|BaseModel|@Valid")
    RATE_RE = re.compile(r"rate.?limit|throttle|slowDown|Limiter|Rack::Attack", re.I)
    AUTH_GATE = ("passport", "jwt", "jsonwebtoken", "login", "authenticat", "authoriz", "requireauth", "verifytoken", "next-auth",
                 "getserversession", "permission", "depends(get_current", "preauthorize", "auth_required", "oauth2passwordbearer",
                 "httpbearer", "clerk", "auth0", "supabase.auth", "middleware(", "before_action")
    for full in walk(root, extra, rules, only_file):
        rel = os.path.relpath(full, root).replace("\\", "/")
        ext = os.path.splitext(rel)[1].lower()
        if os.path.basename(rel) in MANIFEST_NAMES:
            manifest_texts.append(read_text(full) or "")
        if ext not in SRC_EXT and ext not in SPEC_EXT and ext not in (".html", ".htm"):
            continue
        text = read_text(full)
        if text is None:
            continue
        if ext in SPEC_EXT:
            spec_files.append((rel, ext, text))
            continue
        if ext in SRC_EXT and is_generated(rel, text):
            continue
        if ext in (".html", ".htm"):
            hli = LineIndex(text)
            for m in FORM_NO_HANDLER.finditer(text):
                ui_gaps.append((f"{rel}:{hli.line_no(m.start())}", "form with no action or submit handler", "medium"))
            continue
        if is_test_path(rel):
            test_text.append(text)
            continue
        src_text.append(text)
        if ext in (".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".rs", ".go"):
            import_backends.update(detect_backends_from_imports(text))
        low = text.lower()
        if not has_auth and any(k in low for k in AUTH_GATE) and AUTH_WORDS.search(text):
            has_auth = True
        if not has_validation and VALIDATION_RE.search(text):
            has_validation = True
        if not has_ratelimit and ("limit" in low or "throttle" in low or "slowdown" in low or "attack" in low) and RATE_RE.search(text):
            has_ratelimit = True
        if not has_signature and "webhook" in low and re.search(r"signature|hmac|verify", low):
            has_signature = True
        if FILE_IGNORE in "\n".join(text.splitlines()[:30]):
            continue
        extract_file(ctx, rel, ext, text)
        if ext == ".cs" and "Microsoft.AspNetCore" in text:
            aspnet = True
        if ext in (".jsx", ".tsx", ".vue", ".svelte", ".py"):
            uli = LineIndex(text)
            if ext != ".py":
                for m in FORM_NO_HANDLER.finditer(text):
                    ui_gaps.append((f"{rel}:{uli.line_no(m.start())}", "form with no action or submit handler", "medium"))
            else:
                for m in ARGPARSE_NO_HELP.finditer(text):
                    ui_gaps.append((f"{rel}:{uli.line_no(m.start())}", "CLI subcommand registered without help text", "low"))
        if NEXT_PAGE.match(rel) or ext in (".vue", ".svelte") or (
                ext in (".jsx", ".tsx", ".js", ".ts") and re.search(r"(^|/)(components|views|screens|pages)/", rel)):
            pages.append(rel)
        li = LineIndex(text)
        for pat, kind in MODEL_PATTERNS:
            for m in pat.finditer(text):
                models.append((m.group(1), kind, f"{rel}:{li.line_no(m.start())}"))
        for pat in CLI_PATTERNS:
            for m in pat.finditer(text):
                if m.group(1):
                    cli_cmds.append((m.group(1), f"{rel}:{li.line_no(m.start())}"))
        for pat, kind in JOB_PATTERNS:
            for m in pat.finditer(text):
                jobs.append((kind, f"{rel}:{li.line_no(m.start())}"))
        if ext in (".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte"):
            for m in FRONT_CALL.finditer(text):
                p = re.sub(r"\$\{[^}]*\}", ":id", m.group(1)).split("?")[0]
                front_calls.append((norm_path(p), f"{rel}:{li.line_no(m.start())}"))

    routes = finalize_routes(ctx)
    backends = detect_backends(manifest_texts)
    for name, ok in import_backends.items():
        backends.setdefault(name, ok)
    if aspnet:
        backends["ASP.NET Core"] = True
    warnings = []
    if backends and not routes:
        warnings.append(f"Backend framework(s) detected ({', '.join(sorted(backends))}) but NO routes were extracted. "
                        "The inventory is incomplete (unsupported or dynamic routing); do not read the empty results below as clean.")
    if not backends and not routes and len(src_text) >= 5:
        warnings.append(f"0 routes and no server framework were found in {len(src_text)} source files. If this project serves requests, "
                        "the framework is unsupported or loaded dynamically and the inventory is incomplete; if it is a library, CLI, or "
                        "frontend-only project, ignore this.")
    if ctx.unresolved:
        shown = ", ".join(ctx.unresolved[:5]) + (f" (+{len(ctx.unresolved) - 5} more)" if len(ctx.unresolved) > 5 else "")
        warnings.append(f"Route prefixes could not be resolved, so these routes may show the wrong path: {shown}.")
    unsupported = sorted(n for n, ok in backends.items() if not ok)
    if unsupported:
        warnings.append(f"Route extraction does not support: {', '.join(unsupported)}. Routes defined with these frameworks are missing from the inventory.")

    # ---------- counterpart checks ----------
    gaps = []
    by_path = defaultdict(set)
    for me, p, _ in routes:
        by_path[p].add(me)

    def methods(p):
        s = set(by_path.get(p, set()))
        if s & {"ALL", "ANY"}:
            s |= {"GET", "POST", "PUT", "PATCH", "DELETE"}
        return s

    collections = [p for p in by_path if p != "/" and not p.endswith("/:id")]
    for c in sorted(collections):
        item = c + "/:id"
        cm, im = methods(c), methods(item)
        if "POST" in cm and item in by_path:
            if not (im & {"PUT", "PATCH"}):
                gaps.append((f"POST {c} exists but no PUT/PATCH {item}", "no edit/update endpoint for a creatable resource", "medium"))
            if "DELETE" not in im:
                gaps.append((f"POST {c} exists but no DELETE {item}", "no delete endpoint for a creatable resource", "medium"))
        if "POST" in cm and item not in by_path and "GET" in cm and len(by_path) > 3:
            gaps.append((f"{c} has list/create but no item route {item}", "can't read, edit, or delete a single item", "medium"))
        if item in by_path and "GET" in im and "GET" not in cm and "POST" not in cm and len(by_path) > 3:
            gaps.append((f"GET {item} exists but no list route GET {c}", "no way to list items", "low"))

    all_paths = " ".join(by_path).lower()

    def has_kw(*kw):
        return any(k in all_paths for k in kw)

    if has_kw("login", "signin", "sign-in", "auth/token"):
        if not has_kw("logout", "signout", "sign-out", "revoke"):
            gaps.append(("login route without logout/revoke route", "sessions/tokens can't be ended server-side", "medium"))
        if not has_kw("register", "signup", "sign-up", "users"):
            gaps.append(("login route without a register/signup route", "no way to create accounts (may be intentional)", "low"))
        if not has_kw("forgot", "reset", "recover"):
            gaps.append(("login route without password reset/recovery routes", "locked-out users can't recover", "medium"))
    if has_kw("register", "signup", "sign-up") and not has_kw("verify", "confirm", "activate"):
        gaps.append(("signup route without email verification/confirm route", "unverified emails accepted", "low"))
    if has_kw("webhook") and not has_signature:
        gaps.append(("webhook route with no signature/HMAC verification found in source", "forged webhook calls possible", "high"))
    if routes and not any(HEALTH_RE.search(p) for p in by_path):
        gaps.append(("no health/readiness endpoint", "orchestrators/monitors can't probe the service", "low"))
    if routes and not has_auth:
        gaps.append(("routes exist but no authentication/authorization code detected anywhere", "may be public-by-default; confirm intent", "high"))
    if any(ms & {"POST", "PUT", "PATCH", "DELETE", "ALL", "ANY"} for ms in by_path.values()) and not has_validation:
        gaps.append(("mutating routes but no validation library/schema detected", "input may be unvalidated", "medium"))
    if routes and not has_ratelimit:
        gaps.append(("no rate limiting/throttling detected", "abuse and brute-force exposure on public routes", "medium"))

    # ---------- spec drift ----------
    spec_drift = []
    spec_ops, gql_fields, proto_rpcs = set(), set(), set()
    tokens = set()
    for rel, ext, text in spec_files:
        if ext in (".json", ".yml", ".yaml"):
            spec_ops |= parse_openapi(text, ext)
        elif ext in (".graphql", ".gql", ".graphqls"):
            gql_fields |= parse_graphql(text)
        elif ext == ".proto":
            proto_rpcs |= parse_proto(text)
    if gql_fields or proto_rpcs:
        tokens = set(TOKEN_RE.findall("\n".join(src_text)))
    if spec_ops and routes:
        for me, sp in sorted(spec_ops):
            if not any((r[0] == me or r[0] in ("ALL", "ANY")) and path_match(sp, r[1]) for r in routes):
                spec_drift.append((f"{me} {sp}", "documented in the OpenAPI spec but no matching route found in code", "medium"))
        for me, p, loc in routes:
            if not any((me == s[0] or me in ("ALL", "ANY")) and path_match(s[1], p) for s in spec_ops):
                spec_drift.append((f"{me} {p}  ({loc})", "route exists in code but is missing from the OpenAPI spec", "low"))
    elif spec_ops and not routes:
        spec_drift.append((f"OpenAPI spec lists {len(spec_ops)} operations", "no routes were detected in code to compare (unsupported framework?)", "low"))
    for f in sorted(gql_fields):
        if f not in tokens:
            spec_drift.append((f"GraphQL field {f}", "in the schema but never referenced in source (resolver missing?)", "medium"))
    for r in sorted(proto_rpcs):
        if r not in tokens:
            spec_drift.append((f"gRPC method {r}", "in the .proto but never referenced in source (generated code may live elsewhere)", "low"))

    # ---------- tests / frontend / models ----------
    tests_blob = "\n".join(test_text)
    untested = []
    if tests_blob:
        for me, p, loc in routes:
            segs = [s for s in p.split("/") if s and s != ":id"]
            if segs and segs[-1] not in tests_blob:
                untested.append((me, p, loc))
    elif routes:
        gaps.append(("routes exist but there are no test files at all", "nothing verifies endpoint behavior", "high"))

    rx = [re.compile("^" + re.escape(p).replace(re.escape(":id"), "[^/]+") + "/?$") for p in by_path]
    broken_calls = []
    if routes:
        for p, loc in front_calls:
            cands = {p, re.sub(r"^/api(/v\d+)?", "", p) or "/"}
            if not any(r.match(c) for r in rx for c in cands):
                broken_calls.append((p, loc))

    corpus = "\n".join(src_text)
    unused_models = [(n, loc) for n, _, loc in models if len(n) >= 3 and corpus.count(n) <= 1]

    result = {
        "schema_version": 2,
        "root": root,
        "warnings": warnings,
        "ui_cli_gaps": [{"location": l, "finding": f, "severity": sv} for l, f, sv in ui_gaps],
        "routes": [{"method": m, "path": p, "location": l} for m, p, l in sorted(routes, key=lambda r: (r[1], r[0]))],
        "models": [{"name": n, "kind": k, "location": l} for n, k, l in models],
        "cli_commands": [{"name": n, "location": l} for n, l in cli_cmds],
        "background_jobs": [{"kind": k, "location": l} for k, l in jobs],
        "ui_files": sorted(set(pages)),
        "frontend_api_calls": [{"path": p, "location": l} for p, l in front_calls],
        "counterpart_gaps": [{"finding": f, "why": w, "severity": s} for f, w, s in gaps],
        "spec_drift": [{"finding": f, "why": w, "severity": s} for f, w, s in spec_drift],
        "routes_not_mentioned_in_tests": [{"method": m, "path": p, "location": l} for m, p, l in untested],
        "frontend_calls_without_backend_route": [{"path": p, "location": l} for p, l in broken_calls],
        "models_never_referenced": [{"name": n, "location": l} for n, l in unused_models],
    }
    if args.json:
        print(json.dumps(result, indent=2))
        return

    order = {"high": 0, "medium": 1, "low": 2}
    print(f"INVENTORY: {path}")
    print("=" * 72)
    print(f"Routes: {len(routes)}  Models: {len(models)}  CLI cmds: {len(cli_cmds)}  Jobs: {len(jobs)}  UI files: {len(set(pages))}  Frontend API calls: {len(front_calls)}")
    print()
    for w in warnings:
        print(f"WARNING: {w}\n")
    if routes:
        print("ROUTES (mount prefixes resolved where detectable)")
        for m, p, l in sorted(routes, key=lambda r: (r[1], r[0]))[:80]:
            print(f"  {m:7s} {p:38s} {l}")
        if len(routes) > 80:
            print(f"  ... {len(routes) - 80} more (use --json)")
        print()
    if models:
        print("MODELS")
        for n, k, l in models[:40]:
            print(f"  {n:25s} {k:20s} {l}")
        print()
    if cli_cmds:
        print("CLI COMMANDS:", ", ".join(sorted({n for n, _ in cli_cmds})[:40]))
        print()
    if jobs:
        print("BACKGROUND JOBS / SCHEDULES")
        for k, l in jobs[:25]:
            print(f"  {k:22s} {l}")
        print()
    print("MISSING COUNTERPARTS (verify!)")
    if gaps:
        for f, w, s in sorted(gaps, key=lambda g: order[g[2]]):
            print(f"  [{s.upper():6s}] {f}\n           -> {w}")
    else:
        print("  (not assessed: no routes were extracted)" if (backends and not routes) else "  (none detected)")
    print()
    if spec_drift:
        print("SPEC vs CODE DRIFT (verify!)")
        for f, w, s in sorted(spec_drift, key=lambda g: order[g[2]])[:40]:
            print(f"  [{s.upper():6s}] {f}\n           -> {w}")
        print()
    if ui_gaps:
        print("UI / CLI GAPS (verify!)")
        for l, f, sv in ui_gaps[:25]:
            print(f"  [{sv.upper():6s}] {l}  {f}")
        print()
    if untested:
        print(f"ROUTES NOT MENTIONED IN ANY TEST ({len(untested)})")
        for m, p, l in untested[:25]:
            print(f"  {m:7s} {p}  ({l})")
        print()
    if broken_calls:
        print(f"FRONTEND CALLS WITH NO MATCHING BACKEND ROUTE ({len(broken_calls)}; may be proxied/external)")
        for p, l in broken_calls[:25]:
            print(f"  {p}  ({l})")
        print()
    if unused_models:
        print(f"MODELS NEVER REFERENCED ELSEWHERE ({len(unused_models)})")
        for n, l in unused_models[:25]:
            print(f"  {n}  ({l})")
        print()
    print("NOTE: heuristic extraction. Confirm each lead in the code before reporting.")


if __name__ == "__main__":
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (AttributeError, ValueError):
        pass
    main()
