#!/usr/bin/env python3
# gapfinder: ignore-file
"""scan_gaps.py - mechanical first pass for the gap-finder skill.

Walks a project and reports LEADS about missing, unfinished, or risky code.
Output is pattern matching, not proof: verify every finding by reading the code
(see references/false-positives.md). Secret VALUES are never printed.

Usage:
    python3 scan_gaps.py PATH                     # PATH may be a directory or one file
    python3 scan_gaps.py PATH --json | --markdown | --sarif
    python3 scan_gaps.py PATH --only secrets,stubs --min-severity medium
    python3 scan_gaps.py PATH --exclude legacy,docs/generated
    python3 scan_gaps.py PATH --max-files 5000 --progress --fast --duplicates
    python3 scan_gaps.py PATH --fail-on high                  # exit 1 if any lead >= high (CI)
    python3 scan_gaps.py PATH --write-baseline gf.base.json   # accept current leads...
    python3 scan_gaps.py PATH --baseline gf.base.json         # ...then report only NEW ones
    python3 scan_gaps.py --list-categories

Suppression: `gapfinder: ignore` in a comment on a line, `gapfinder: ignore-file` in the
first 30 lines, or globs in .gapfinderignore (`glob` or `glob cat1,cat2`). A root
.gitignore is honored (--no-gitignore to disable).
"""
import argparse
import bisect
import hashlib
import io
import json
import os
import re
import sys
import tokenize
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (FILE_IGNORE, INLINE_IGNORE, IgnoreRules, LineIndex, git_tracked,  # noqa: E402
                     is_test_path, read_text, run_git, walk)

SCHEMA_VERSION = 2
CODE_EXT = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".go",
    ".rs", ".java", ".kt", ".swift", ".rb", ".php", ".cs", ".c", ".cc", ".cpp", ".h",
    ".hpp", ".dart", ".scala", ".sh", ".html", ".htm", ".css", ".scss", ".sql", ".lua",
    ".ex", ".exs", ".tf", ".sol",
}
LOGIC_EXT = CODE_EXT - {".html", ".htm", ".css", ".scss", ".sql", ".sh", ".tf"}
CONFIG_EXT = {".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".properties", ".conf", ".cnf",
              ".config", ".tfvars", ".ipynb"}
KV_CONFIG_EXT = {".yml", ".yaml", ".toml", ".ini", ".cfg", ".properties", ".conf", ".cnf", ".config", ".tfvars"}
TEXT_EXT = CODE_EXT | CONFIG_EXT | {".md", ".txt", ".rst", ".env"}
C_LIKE = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".rs", ".cs", ".php", ".swift",
          ".c", ".cc", ".cpp", ".h", ".hpp", ".scala", ".dart", ".vue", ".svelte", ".sol", ".css", ".scss"}
HASH_COMMENT = {".rb", ".sh", ".ex", ".exs", ".tf"}

# category -> (default severity, description)
CATEGORIES = {
    "secrets": ("high", "possible hardcoded secrets / committed secret files (verify!)"),
    "insecure": ("high", "risky patterns (eval, verify=False, SQL concat, wildcard CORS...)"),
    "stubs": ("high", "stubs / not implemented"),
    "swallowed": ("medium", "swallowed errors"),
    "markers": ("medium", "TODO/FIXME/HACK markers"),
    "skipped-tests": ("medium", "skipped / disabled tests"),
    "dead-ui": ("medium", "dead links / empty handlers"),
    "env-undocumented": ("medium", "env vars used but not documented"),
    "html": ("medium", "HTML basics (title, lang, viewport, alt)"),
    "docker": ("medium", "Dockerfile issues"),
    "package": ("medium", "package.json hygiene"),
    "placeholder": ("low", "placeholder text"),
    "debug": ("low", "leftover debug statements"),
    "large-files": ("low", "very large files"),
    "orphans": ("low", "possibly unreferenced modules (low confidence)"),
    "duplicates": ("low", "duplicated code blocks (opt-in: --duplicates; low confidence)"),
    "git": ("low", "git hygiene (unmerged branches)"),
}
SEV_ORDER = {"high": 0, "medium": 1, "low": 2}
SPAN_SKIP_CATS = {"insecure", "stubs", "swallowed", "placeholder", "dead-ui"}

MARKER_RE = re.compile(r"\b(?:TODO|FIXME|HACK|XXX|TBD|WIP)\b")
COMMENT_HINT = ("#", "//", "/*", "*", "<!--", "--", ";")
# (regex, label, severity)
STUB_PATTERNS = [
    (re.compile(r"raise\s+NotImplementedError"), "NotImplementedError (often an abstract method)", "low"),
    (re.compile(r"throw\s+new\s+Error\(\s*['\"`][^'\"`\n]*(?:not\s+implemented|todo|unimplemented)", re.I), "JS 'not implemented' throw", "high"),
    (re.compile(r"\b(?:todo|unimplemented)!\s*\("), "Rust todo!/unimplemented!", "high"),
    (re.compile(r"panic\(\s*\"(?:not implemented|todo)", re.I), "Go panic not implemented", "high"),
    (re.compile(r"NotImplementedException|UnsupportedOperationException\(\s*\"?(?:not|todo)", re.I), "Java/C# not implemented", "high"),
    (re.compile(r"fatalError\(\s*\"(?:not implemented|todo)", re.I), "Swift fatalError not implemented", "high"),
]
PY_STUB_RE = re.compile(
    r"^[ \t]*(?:async[ \t]+)?def[ \t]+(\w+)\([^)\n]*\)[^:\n]*:[ \t]*\n(?:[ \t]*#[^\n]*\n)*[ \t]+(?:pass|\.\.\.)[ \t]*$", re.M)
SKIP_TEST_RE = re.compile(
    r"(?:@pytest\.mark\.skip|@unittest\.skip|\b(?:xit|xdescribe|xtest)\(|\b(?:it|describe|test)\.skip\(|@Ignore\b|@Disabled\b|\bt\.Skip\(|#\[ignore\])")
SWALLOW_PATTERNS = [
    (re.compile(r"except\s*(?:\w+(?:\s+as\s+\w+)?)?\s*:\s*pass\b"), "Python except: pass"),
    (re.compile(r"catch\s*(?:\(\s*\w*\s*\))?\s*\{\s*\}"), "empty catch block"),
    (re.compile(r"\.catch\(\s*\(?\s*\w*\s*\)?\s*=>\s*\{\s*\}\s*\)"), "empty promise catch"),
    (re.compile(r"if err != nil \{\s*\}"), "Go ignored error"),
    (re.compile(r"\b_\s*,\s*_\s*=\s*\w+\("), "Go discarded values/error"),
]

# ------------------------------ secrets ------------------------------
PROVIDER_SECRETS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP |ENCRYPTED )?PRIVATE KEY-----(?:\s|\\n|\\r)*[A-Za-z0-9+/=]{40,}"), "private key (header plus key body)"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"), "GitHub token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{40,}"), "GitHub fine-grained token"),
    (re.compile(r"glpat-[A-Za-z0-9_\-]{20,}"), "GitLab token"),
    (re.compile(r"sk_live_[0-9a-zA-Z]{16,}"), "Stripe live secret key"),
    (re.compile(r"rk_live_[0-9a-zA-Z]{16,}"), "Stripe live restricted key"),
    (re.compile(r"whsec_[0-9a-zA-Z]{20,}"), "Stripe webhook secret"),
    (re.compile(r"(?<![A-Za-z0-9])sk-ant-[A-Za-z0-9_\-]{20,}"), "Anthropic API key"),
    (re.compile(r"(?<![A-Za-z0-9])sk-(?:proj-)?[A-Za-z0-9_\-]{32,}"), "API-key-like string (sk-...)"),
    (re.compile(r"AIza[0-9A-Za-z_\-]{35}"), "Google API key"),
    (re.compile(r"SG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}"), "SendGrid key"),
    (re.compile(r"npm_[A-Za-z0-9]{36}"), "npm token"),
    (re.compile(r"shp(?:at|ca|pa)_[a-f0-9]{32}"), "Shopify token"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"), "JWT"),
    (re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s:'\"/@]+:[^\s@'\"]+@"), "DB/broker URL with embedded password"),
]
SECRET_WORDS = r"(?:api[_-]?key|apikey|secret|passwd|password|token|auth[_-]?key|private[_-]?key|access[_-]?key|credential|dsn)"
KW_RE = re.compile(r"(?i)api[_-]?key|apikey|secret|passwd|password|token|auth[_-]?key|private[_-]?key|access[_-]?key|credential|dsn")
KW_WORDS = ("secret", "password", "passwd", "token", "apikey", "api_key", "api-key", "authkey", "auth_key", "auth-key",
            "privatekey", "private_key", "private-key", "accesskey", "access_key", "access-key", "credential", "dsn", "pwd")
GENERIC_TAIL = re.compile(r"[\w.\-]*['\"]?\s*[:=]\s*['\"](?P<v>[A-Za-z0-9_\-/+=.!@#$%^&*]{10,})['\"]")


def generic_creds(text):
    """Yield (key_start, key, value) for quoted secret-like assignments; anchored on the keyword."""
    for m in KW_RE.finditer(text):
        t = GENERIC_TAIL.match(text, m.end())
        if not t:
            continue
        st = m.start()
        while st > 0 and (text[st - 1].isalnum() or text[st - 1] in "_.-"):
            st -= 1
        key = text[st:m.end()] + re.match(r"[\w.\-]*", text[m.end():]).group(0)
        yield st, key, t.group("v")


ENV_KV = re.compile(
    r"(?im)^[ \t]*(?:export[ \t]+)?(?P<k>[A-Z][A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|PASSWD|API_?KEY|PRIVATE_?KEY|ACCESS_?KEY|AUTH|CREDENTIAL|DSN)[A-Z0-9_]*)[ \t]*=[ \t]*['\"]?(?P<v>[^\s'\"#]{8,})")
CONFIG_KV = re.compile(
    r"(?im)^[ \t]*(?:-[ \t]+)?['\"]?(?P<k>[\w.\-]*(?:" + SECRET_WORDS[3:-1] + r"|pwd)[\w.\-]*)['\"]?[ \t]*[:=][ \t]*['\"]?(?P<v>[^\s'\"#;,{}\[\]]{8,})")
CONN_PASSWORD = re.compile(r"(?i)\b(?:password|pwd)\s*=\s*(?P<v>[^;'\"\s]{8,})\s*;")
FALLBACK_ASSIGN = re.compile(
    r"(?i)\b(?P<k>\w*(?:secret|token|password|passwd|api_?key|private_?key)\w*)\s*=\s*(?:os\.environ\.get|os\.getenv|getenv)\([^,()]+,\s*['\"](?P<v>[^'\"]{8,})['\"]\s*\)")
FALLBACK_JS = re.compile(
    r"(?i)process\.env\.(?P<k>\w*(?:secret|token|password|passwd|api_?key|private_?key)\w*)\s*(?:\|\||\?\?)\s*['\"](?P<v>[^'\"]{8,})['\"]")
PLACEHOLDER_VAL = re.compile(
    r"(?i)example|your|xxx|change|placeholder|dummy|sample|fake|test|redacted|\*{3}|process\.env|todo|^[$<{(]|here|\{\{|%\(|^!|^null$|^none$")
NAME_EXCLUDE = re.compile(
    r"(?i)(?:^|[_.\-])(?:url|uri|file|path|name|header|field|type|endpoint|expir\w*|ttl|length|algorithm|cookie|mode|ref|id|prefix|label|class|version|env|var|param)$")
EXAMPLE_SUFFIX = re.compile(r"\.(example|sample|template|dist|defaults)$", re.I)
SENSITIVE_NAME_RE = re.compile(
    r"(?:^|/)(?:\.env(?:\.[\w.-]+)?|id_rsa|id_ed25519|id_ecdsa|[^/]+\.(?:pem|p12|pfx|key|jks|keystore)|credentials\.json|service-?account[^/]*\.json|\.npmrc|\.pypirc|\.netrc)$",
    re.I)
CONTENT_CHECKED = {".npmrc", ".pypirc", ".netrc"}


def looks_secret(v):
    """Shape check to cut false positives: plain words, identifiers, paths and URLs are not secrets."""
    if PLACEHOLDER_VAL.search(v) or ("://" in v and "@" not in v):
        return False
    if v[0] in "/~." or v.isdigit():
        return False
    if re.search(r"\.(?:pem|key|json|txt|crt|cert|yml|yaml|conf|log)$", v, re.I):
        return False
    if re.fullmatch(r"[A-Za-z]+", v):
        return len(v) >= 20 and not re.fullmatch(r"[a-z]+(?:[A-Z][a-z]+)+|[A-Z][a-z]+(?:[A-Z][a-z]+)+", v)
    if re.fullmatch(r"[A-Za-z_]+", v) or re.fullmatch(r"[A-Za-z]+(?:[-_.][A-Za-z]+)+", v):
        return False
    return True


INSECURE_PATTERNS = [
    (re.compile(r"(?<![.\w])eval\s*\("), "eval()"),
    (re.compile(r"(?<![.\w])exec\s*\(\s*[^)\s]"), "exec()"),
    (re.compile(r"verify\s*=\s*False"), "TLS verification disabled (verify=False)"),
    (re.compile(r"rejectUnauthorized\s*:\s*false"), "TLS verification disabled"),
    (re.compile(r"shell\s*=\s*True"), "subprocess shell=True"),
    (re.compile(r"(?i)\b(?:select|insert|update|delete)\b[^\n]{0,80}['\"]\s*\+\s*\w+"), "SQL built by string concatenation"),
    (re.compile(r"(?i)\bf['\"]\s*(?:select|insert|update|delete)\b[^\n]*\{"), "SQL built with f-string"),
    (re.compile(r"(?i)origin\s*:\s*['\"]\*['\"]|Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*"), "wildcard CORS origin"),
    (re.compile(r"\.innerHTML\s*="), "innerHTML assignment"),
    (re.compile(r"dangerouslySetInnerHTML"), "dangerouslySetInnerHTML"),
    (re.compile(r"\bDEBUG\s*=\s*True\b"), "DEBUG = True"),
    (re.compile(r"hashlib\.(?:md5|sha1)\((?![^)\n]*usedforsecurity\s*=\s*False)"), "weak hash (md5/sha1)"),
    (re.compile(r"pickle\.loads?\("), "pickle deserialization"),
    (re.compile(r"yaml\.load\((?![^)\n]*Loader)"), "yaml.load without safe loader"),
    (re.compile(r"app\.run\([^)\n]*debug\s*=\s*True"), "Flask debug=True"),
    (re.compile(r"(?i)Math\.random\(\)[^\n]*(?:token|secret|password|session)"), "Math.random for security value"),
    (re.compile(r"['\"]http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|example\.|www\.w3\.org|schemas\.|json-schema\.org|purl\.org|ogp\.me|www\.sitemaps\.org|xmlns)[^'\"\s]+"), "plain http:// URL"),
]
INSECURE_NEEDLES = {
    "eval()": ("eval",), "exec()": ("exec",), "TLS verification disabled (verify=False)": ("verify",),
    "TLS verification disabled": ("rejectunauthorized",), "subprocess shell=True": ("shell",),
    "SQL built by string concatenation": ("select", "insert", "update", "delete"),
    "SQL built with f-string": ("select", "insert", "update", "delete"), "wildcard CORS origin": ("origin",),
    "innerHTML assignment": ("innerhtml",), "dangerouslySetInnerHTML": ("dangerouslyset",), "DEBUG = True": ("debug",),
    "weak hash (md5/sha1)": ("hashlib",), "pickle deserialization": ("pickle",), "yaml.load without safe loader": ("yaml.load",),
    "Flask debug=True": ("debug",), "Math.random for security value": ("math.random",), "plain http:// URL": ("http://",),
}
DEAD_UI_PATTERNS = [
    (re.compile(r"href\s*=\s*['\"]#['\"]"), 'link with href="#"'),
    (re.compile(r"on[cC]lick\s*=\s*\{\s*\(\s*\)\s*=>\s*\{\s*\}\s*\}"), "empty onClick handler"),
    (re.compile(r"onclick\s*=\s*['\"]\s*['\"]"), "empty onclick attribute"),
    (re.compile(r"href\s*=\s*['\"]javascript:void"), "javascript:void link"),
]
PLACEHOLDER_RE = re.compile(r"(?i)lorem ipsum|changeme|your[-_ ]api[-_ ]key|coming soon|replace[-_ ]me|insert[-_ ]\w+[-_ ]here|foo@bar|test@test")
DEBUG_RE = re.compile(r"(?:\bconsole\.log\(|\bdebugger\b|\bprint\(\s*['\"]debug|\bpdb\.set_trace|\bbreakpoint\(\)|\bvar_dump\(|\bdd\()")
ENV_USE_PATTERNS = [
    re.compile(r"process\.env\.([A-Z][A-Z0-9_]+)"),
    re.compile(r"process\.env\[['\"]([A-Z][A-Z0-9_]+)['\"]\]"),
    re.compile(r"os\.environ(?:\.get)?\(?\[?['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"import\.meta\.env\.([A-Z][A-Z0-9_]+)"),
    re.compile(r"ENV\[['\"]([A-Z][A-Z0-9_]+)['\"]\]"),
    re.compile(r"getenv\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"env::var\(\s*\"([A-Z][A-Z0-9_]+)\""),
    re.compile(r"System\.getenv\(\s*\"([A-Z][A-Z0-9_]+)\""),
    re.compile(r"Environment\.GetEnvironmentVariable\(\s*\"([A-Z][A-Z0-9_]+)\""),
    re.compile(r"(?<![\w.])env\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
]
ENV_BUILTINS = {"NODE_ENV", "PATH", "HOME", "PWD", "USER", "SHELL", "LANG", "TERM", "CI", "DEBUG", "TZ", "HOSTNAME", "PORT"}
TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")

MANIFESTS = {
    "package.json": "Node/JS", "pyproject.toml": "Python", "requirements.txt": "Python",
    "setup.py": "Python", "Pipfile": "Python", "Cargo.toml": "Rust", "go.mod": "Go",
    "pom.xml": "Java (Maven)", "build.gradle": "Java/Kotlin (Gradle)", "build.gradle.kts": "Kotlin (Gradle)",
    "Gemfile": "Ruby", "composer.json": "PHP", "pubspec.yaml": "Dart/Flutter",
    "Package.swift": "Swift", "mix.exs": "Elixir", "deno.json": "Deno",
}
ENTRY_STEMS = {
    "index", "main", "app", "__init__", "__main__", "manage", "setup", "conftest", "wsgi", "asgi", "server",
    "cli", "settings", "config", "types", "constants", "mod", "lib", "build", "gulpfile", "models", "views",
    "urls", "admin", "apps", "signals", "tasks", "consumers", "routing", "schema", "forms", "serializers",
}
ORPHAN_SKIP_SEGMENTS = {"pages", "app", "public", "static", "scripts", "bin", "commands", "cmd", "examples",
                        "docs", "migrations", "seeds", "plugins", "templates"}
GEN_NAME_RE = re.compile(
    r"(?:\.min\.(?:js|css)|[.-]min\.js|\.bundle\.js|\.chunk\.js|\.packed\.js|-bundle\.js|\.generated\.\w+|_pb2(?:_grpc)?\.py|\.pb\.go|\.designer\.cs)$")
GEN_HEAD_RE = re.compile(r"(?i)@generated|do not edit|code generated|auto-?generated|automatically generated|generated by")


def is_generated(rel, text):
    if GEN_NAME_RE.search(rel):
        return True
    if GEN_HEAD_RE.search(text[:600]):
        return True
    return len(text) > 20000 and text.count("\n") < len(text) / 800   # minified: very long lines


class Findings:
    def __init__(self):
        self.items = []
        self._seen = set()

    def add(self, cat, loc, detail="", sev=None, fp=None):
        key = (cat, loc, detail)
        if key in self._seen:
            return
        self._seen.add(key)
        fp = fp or hashlib.sha1(f"{cat}|{loc}|{detail}".encode()).hexdigest()[:16]
        self.items.append({"category": cat, "severity": sev or CATEGORIES[cat][0], "location": loc,
                           "detail": detail, "fingerprint": fp})


class Emitter:
    """Adds a finding for a match position unless suppressed; returns the line number or None."""

    def __init__(self, F, rel, text, rules, spans=None):
        self.F, self.rel, self.rules = F, rel, rules
        self.li = LineIndex(text)
        self.spans = spans or []
        self._starts = [s for s, _ in self.spans]

    def in_span(self, pos):
        i = bisect.bisect_right(self._starts, pos) - 1
        return i >= 0 and pos < self.spans[i][1]

    def __call__(self, cat, pos, detail=None, sev=None):
        if self.spans and cat in SPAN_SKIP_CATS and self.in_span(pos):
            return None
        n = self.li.line_no(pos)
        lt = self.li.line_text(n)
        if INLINE_IGNORE in lt or self.rules.gf_match(self.rel, cat):
            return None
        d = detail if detail is not None else lt.strip()[:110]
        fp = hashlib.sha1(f"{cat}|{self.rel}|{d}|{lt.strip()}".encode()).hexdigest()[:16]
        self.F.add(cat, f"{self.rel}:{n}", d, sev, fp)
        return n


def comment_spans(text, ext, li):
    """Character spans of comments and docstrings, so code-like text in them isn't flagged."""
    spans = []
    if ext == ".py":
        try:
            for tok in tokenize.generate_tokens(io.StringIO(text).readline):
                is_doc = tok.type == tokenize.STRING and re.match(r"[rRbBuUfF]*('''|\"\"\")", tok.string)
                if tok.type == tokenize.COMMENT or is_doc:
                    s = li.starts[tok.start[0] - 1] + tok.start[1]
                    e = li.starts[min(tok.end[0] - 1, len(li.starts) - 1)] + tok.end[1]
                    spans.append((s, e))
        except (tokenize.TokenError, IndentationError, SyntaxError, IndexError):
            pass
    elif ext in C_LIKE:
        spans += [(m.start(), m.end()) for m in re.finditer(r"/\*.*?\*/", text, re.S)]
        spans += [(m.start(), m.end()) for m in re.finditer(r"(?m)^[ \t]*//[^\n]*", text)]
    elif ext in HASH_COMMENT:
        spans += [(m.start(), m.end()) for m in re.finditer(r"(?m)^[ \t]*#[^\n]*", text)]
    spans.sort()
    return spans


def secret_scan(em, text, base, is_env, is_kv_config):
    """Run all secret detectors; returns nothing. Values are never recorded."""
    hit = set()
    low = text.lower()

    def add(pos, label):
        n = em("secrets", pos, label)
        if n:
            hit.add(n)

    for pat, label in PROVIDER_SECRETS:
        for m in pat.finditer(text):
            add(m.start(), label)
    if is_env:
        for m in ENV_KV.finditer(text):
            if PLACEHOLDER_VAL.search(m.group("v")) or em.li.line_no(m.start("k")) in hit:
                continue
            add(m.start("k"), f"{m.group('k')} has a non-placeholder value in {base}")
    if not any(w in low for w in KW_WORDS):
        return
    if is_kv_config:
        for m in CONFIG_KV.finditer(text):
            if em.li.line_no(m.start("k")) in hit or NAME_EXCLUDE.search(m.group("k")) or not looks_secret(m.group("v")):
                continue
            add(m.start("k"), f"secret-like setting '{m.group('k')}' has an inline value")
    if "password" in low or "pwd" in low:
        for m in CONN_PASSWORD.finditer(text):
            if looks_secret(m.group("v")) and em.li.line_no(m.start()) not in hit:
                add(m.start(), "password inside a connection string")
    if "getenv" in low or "environ" in low or "process.env" in low:
        for pat in (FALLBACK_ASSIGN, FALLBACK_JS):
            for m in pat.finditer(text):
                if looks_secret(m.group("v")) and em.li.line_no(m.start()) not in hit:
                    add(m.start(), f"hardcoded fallback value for secret-like '{m.group('k')}'")
    for st, key, v in generic_creds(text):
        if em.li.line_no(st) in hit or NAME_EXCLUDE.search(key) or not looks_secret(v):
            continue
        add(st, "hardcoded credential-like value")


def detect_frameworks(root, files):
    hints = set()
    pkg = os.path.join(root, "package.json")
    if os.path.exists(pkg):
        try:
            with open(pkg, encoding="utf-8") as fh:
                data = json.load(fh)
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            table = {
                "react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt", "svelte": "Svelte",
                "express": "Express", "fastify": "Fastify", "koa": "Koa", "@nestjs/core": "NestJS",
                "electron": "Electron", "react-native": "React Native", "expo": "Expo",
                "discord.js": "discord.js bot", "telegraf": "Telegram bot", "@slack/bolt": "Slack bot",
                "openai": "OpenAI SDK (LLM app)", "@anthropic-ai/sdk": "Anthropic SDK (LLM app)",
                "langchain": "LangChain (LLM app)", "stripe": "Stripe payments", "prisma": "Prisma ORM",
                "mongoose": "Mongoose", "jest": "Jest", "vitest": "Vitest", "mocha": "Mocha",
                "cypress": "Cypress", "playwright": "Playwright", "phaser": "Phaser (game)",
                "three": "three.js", "typescript": "TypeScript", "eslint": "ESLint", "prettier": "Prettier",
                "socket.io": "Socket.IO (realtime)", "ws": "WebSocket server", "bullmq": "BullMQ (jobs)",
                "@aws-sdk/client-s3": "AWS S3", "firebase": "Firebase", "supabase": "Supabase",
            }
            for k, v in table.items():
                if k in deps:
                    hints.add(v)
            if data.get("bin"):
                hints.add("CLI (package.json bin)")
            if data.get("main") or data.get("exports") or data.get("module"):
                hints.add("possible library (exports/main)")
        except Exception:
            pass
    texts = ""
    for name in ("requirements.txt", "pyproject.toml", "Pipfile", "Gemfile", "composer.json", "go.mod",
                 "Cargo.toml", "pubspec.yaml", "pom.xml"):
        p = os.path.join(root, name)
        if os.path.exists(p):
            t = read_text(p)
            if t:
                texts += "\n" + t.lower()
    table2 = {
        "django": "Django", "flask": "Flask", "fastapi": "FastAPI", "pytest": "pytest", "sqlalchemy": "SQLAlchemy",
        "openai": "OpenAI SDK (LLM app)", "anthropic": "Anthropic SDK (LLM app)", "langchain": "LangChain (LLM app)",
        "torch": "PyTorch (ML)", "tensorflow": "TensorFlow (ML)", "pandas": "pandas (data)", "airflow": "Airflow (pipeline)",
        "discord": "Discord bot", "telegram": "Telegram bot", "pygame": "pygame (game)", "click": "click (CLI)",
        "typer": "Typer (CLI)", "rails": "Rails", "sinatra": "Sinatra", "laravel": "Laravel",
        "gin-gonic": "Gin (Go)", "actix": "Actix (Rust)", "axum": "Axum (Rust)", "flutter": "Flutter",
        "stripe": "Stripe payments", "celery": "Celery (jobs)", "spring-boot": "Spring Boot",
    }
    for k, v in table2.items():
        if k in texts:
            hints.add(v)
    for f in files:
        b = os.path.basename(f)
        if b == "Dockerfile":
            hints.add("Docker")
        elif b.endswith(".tf"):
            hints.add("Terraform (IaC)")
        elif b == "AndroidManifest.xml":
            hints.add("Android")
        elif b == "Info.plist":
            hints.add("iOS/macOS")
        elif b.endswith(".ipynb"):
            hints.add("Jupyter notebooks")
        elif b.endswith(".sol"):
            hints.add("Solidity (smart contracts)")
    return sorted(hints)


def check_html(rel, text, F):
    low = text.lower()
    if "<html" not in low and "<!doctype" not in low:
        return
    if "<title" not in low:
        F.add("html", rel, "missing <title>")
    if re.search(r"<html(?![^>]*\blang=)", low):
        F.add("html", rel, "<html> has no lang attribute")
    if "viewport" not in low:
        F.add("html", rel, "no viewport meta tag (not mobile-ready)")
    for m in re.finditer(r"<img\b(?![^>]*\balt=)[^>]*>", text, re.I):
        F.add("html", f"{rel}:{text.count(chr(10), 0, m.start()) + 1}", "<img> without alt")
    if "<main" not in low and 'role="main"' not in low and len(text) > 2000:
        F.add("html", rel, "no <main> landmark")


def check_dockerfile(rel, text, F):
    lines = [l.strip() for l in text.splitlines()]
    if not any(l.upper().startswith("USER ") for l in lines):
        F.add("docker", rel, "no USER instruction (runs as root)")
    for i, l in enumerate(lines, 1):
        if l.upper().startswith("FROM "):
            parts = l.split()
            if len(parts) > 1 and "$" not in parts[1] and parts[1].lower() != "scratch" and (":latest" in parts[1] or ":" not in parts[1]):
                F.add("docker", f"{rel}:{i}", "unpinned base image (latest/no tag)")
        if re.search(r"(curl|wget)[^|]*\|\s*(sudo\s+)?(ba)?sh", l):
            F.add("docker", f"{rel}:{i}", "pipes remote script to shell")
    if "HEALTHCHECK" not in text.upper():
        F.add("docker", rel, "no HEALTHCHECK (informational)")


def check_package_json(rel, text, F):
    try:
        data = json.loads(text)
    except Exception:
        return
    scripts = data.get("scripts", {}) or {}
    for want in ("test", "build", "lint"):
        if want not in scripts and (want != "build" or data.get("main") is None):
            F.add("package", rel, f"no '{want}' script")
    if "no test specified" in scripts.get("test", ""):
        F.add("package", rel, "default 'no test specified' test script")
    for field in ("description", "license", "repository", "engines"):
        if field not in data and not data.get("private"):
            F.add("package", rel, f"missing '{field}' field")
    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
    for k, v in deps.items():
        if v in ("*", "latest", ""):
            F.add("package", rel, f"dependency '{k}' uses unpinned version '{v}'")


def is_sensitive_file(rel, root):
    base = os.path.basename(rel)
    if not SENSITIVE_NAME_RE.search(rel):
        return False
    if base.startswith(".env") and EXAMPLE_SUFFIX.search(base):
        return False
    if base in CONTENT_CHECKED:
        t = read_text(os.path.join(root, rel)) or ""
        return bool(re.search(r"(?i)auth ?token|password|_auth|token", t))
    return True


def to_sarif(items):
    rules, results = {}, []
    for x in items:
        rid = x["category"]
        rules.setdefault(rid, {"id": rid, "shortDescription": {"text": CATEGORIES[rid][1]}})
        loc = x["location"]
        m = re.match(r"^(.*?):(\d+)$", loc)
        phys = {"artifactLocation": {"uri": m.group(1) if m else loc}}
        if m:
            phys["region"] = {"startLine": int(m.group(2))}
        results.append({"ruleId": rid, "level": {"high": "error", "medium": "warning", "low": "note"}[x["severity"]],
                        "message": {"text": x["detail"] or rid}, "locations": [{"physicalLocation": phys}],
                        "partialFingerprints": {"gapFinder/v1": x["fingerprint"]}})
    return {"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "runs": [{"tool": {"driver": {"name": "gap-finder", "rules": list(rules.values())}}, "results": results}]}


def main():
    ap = argparse.ArgumentParser(description="Scan a project for signs of missing or unfinished work.")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--sarif", action="store_true", help="SARIF 2.1.0 output for code-scanning tools")
    ap.add_argument("--only", help="comma-separated category keys")
    ap.add_argument("--min-severity", choices=["low", "medium", "high"], default="low")
    ap.add_argument("--fail-on", choices=["low", "medium", "high"], help="exit 1 if any lead at/above this severity remains")
    ap.add_argument("--baseline", help="baseline file: hide leads already accepted in it")
    ap.add_argument("--write-baseline", help="write all current leads to this baseline file")
    ap.add_argument("--exclude", default="", help="comma-separated relative path prefixes to skip")
    ap.add_argument("--max-per-category", type=int, default=15)
    ap.add_argument("--max-files", type=int, default=0, help="stop after N files (0 = no limit)")
    ap.add_argument("--progress", action="store_true", help="print progress to stderr")
    ap.add_argument("--fast", action="store_true", help="skip the orphan-module check")
    ap.add_argument("--duplicates", action="store_true", help="enable (slower) duplicate-block detection")
    ap.add_argument("--no-gitignore", action="store_true", help="do not honor the root .gitignore")
    ap.add_argument("--no-git", action="store_true", help="do not call git")
    ap.add_argument("--list-categories", action="store_true")
    args = ap.parse_args()

    if args.list_categories:
        for k, (sev, desc) in CATEGORIES.items():
            print(f"{k:18s} {sev:7s} {desc}")
        return
    if not args.path:
        ap.error("path is required")
    path = os.path.abspath(args.path)
    only_file = None
    if os.path.isfile(path):
        only_file, root = path, os.path.dirname(path)
    elif os.path.isdir(path):
        root = path
    else:
        print(f"error: {path} does not exist", file=sys.stderr)
        sys.exit(2)

    only = {x.strip() for x in args.only.split(",")} if args.only else None
    if only and (only - set(CATEGORIES)):
        print(f"error: unknown categories {sorted(only - set(CATEGORIES))}; try --list-categories", file=sys.stderr)
        sys.exit(2)
    min_sev = SEV_ORDER[args.min_severity]
    extra_exclude = [x.strip().strip("/") for x in args.exclude.split(",") if x.strip()]
    baseline = set()
    if args.baseline:
        try:
            with open(args.baseline, encoding="utf-8") as fh:
                baseline = set(json.load(fh).get("fingerprints", []))
        except (OSError, ValueError) as e:
            print(f"error: cannot read baseline {args.baseline}: {e}", file=sys.stderr)
            sys.exit(2)

    rules = IgnoreRules(root, use_gitignore=not args.no_gitignore)
    all_files = list(walk(root, extra_exclude, rules, only_file))
    truncated = False
    if args.max_files and len(all_files) > args.max_files:
        all_files = all_files[: args.max_files]
        truncated = True
        print(f"warning: stopped at --max-files={args.max_files}; results are partial", file=sys.stderr)
    rels = [os.path.relpath(f, root).replace("\\", "/") for f in all_files]
    basenames = {os.path.basename(r).lower() for r in rels}
    rel_set = set(rels)

    ext_counts = Counter(os.path.splitext(r)[1].lower() for r in rels)
    manifests = sorted({MANIFESTS[os.path.basename(r)] for r in rels if os.path.basename(r) in MANIFESTS})
    frameworks = detect_frameworks(root, all_files)
    code_files = [r for r in rels if os.path.splitext(r)[1].lower() in CODE_EXT]
    test_files = [r for r in code_files if is_test_path(r)]
    src_files = [r for r in code_files if not is_test_path(r) and os.path.splitext(r)[1].lower() in LOGIC_EXT]

    F = Findings()
    env_first, debug_counts, line_counts = {}, Counter(), {}
    doc_parts, df, self_mention = [], Counter(), set()
    dup_index = defaultdict(set)
    generated_skipped = 0

    for idx, (full, rel) in enumerate(zip(all_files, rels)):
        if args.progress and idx and idx % 500 == 0:
            print(f"  scanned {idx}/{len(rels)} files", file=sys.stderr)
        ext = os.path.splitext(rel)[1].lower()
        base = os.path.basename(rel)
        is_env = base.startswith(".env")
        example_like = bool(EXAMPLE_SUFFIX.search(base))
        if not (ext in TEXT_EXT or is_env or base == "Dockerfile" or base.startswith("Dockerfile.")):
            continue
        text = read_text(full)
        if text is None:
            continue
        if ext in (".md", ".txt", ".rst") or (is_env and example_like) or base.startswith("docker-compose") or base == "Dockerfile":
            doc_parts.append(text)
        if base == "Dockerfile" or base.startswith("Dockerfile."):
            check_dockerfile(rel, text, F)

        if ext == ".ipynb":  # scan code cells and outputs for secrets only
            try:
                cells = json.loads(text).get("cells") or []
            except ValueError:
                continue
            for ci, c in enumerate(cells, 1):
                src = c.get("source") or ""
                src = "".join(src) if isinstance(src, list) else str(src)
                out = ""
                for o in c.get("outputs") or []:
                    t = o.get("text") or (o.get("data") or {}).get("text/plain")
                    if t:
                        out += "".join(t) if isinstance(t, list) else str(t)
                for kind, body in (("cell", src), ("output", out)):
                    if body:
                        secret_scan(Emitter(F, f"{rel}#{kind}{ci}", body, rules), body, base, False, False)
            continue

        if (ext in CODE_EXT or ext in CONFIG_EXT) and is_generated(rel, text):
            generated_skipped += 1  # minified/generated: only look for leaked provider keys
            em0 = Emitter(F, rel, text, rules)
            for pat, label in PROVIDER_SECRETS:
                for m in pat.finditer(text):
                    em0("secrets", m.start(), label)
            continue

        if ext in LOGIC_EXT:
            toks = set(TOKEN_RE.findall(text))
            df.update(toks)
            if os.path.splitext(base)[0] in toks:
                self_mention.add(rel)
        if FILE_IGNORE in "\n".join(text.splitlines()[:30]):
            continue
        if base == "package.json" and rel.count("/") <= 2:
            check_package_json(rel, text, F)
        if ext in (".html", ".htm"):
            check_html(rel, text, F)
        if not (ext in CODE_EXT or ext in CONFIG_EXT or is_env):
            continue

        in_test = is_test_path(rel)
        low = text.lower()
        li0 = LineIndex(text)
        em = Emitter(F, rel, text, rules, comment_spans(text, ext, li0))
        line_counts[rel] = text.count("\n") + 1

        if ext in CODE_EXT and any(n in low for n in ("todo", "fixme", "hack", "xxx", "tbd", "wip")):
            for m in MARKER_RE.finditer(text):
                n = em.li.line_no(m.start())
                lt = em.li.line_text(n)
                if any(h in lt for h in COMMENT_HINT):
                    em("markers", m.start(), lt.strip()[:110])
        if ext in CODE_EXT and any(n in low for n in ("skip", "xit(", "xdescribe", "xtest", "@ignore", "@disabled", "#[ignore]")):
            for m in SKIP_TEST_RE.finditer(text):
                em("skipped-tests", m.start())

        if in_test:
            continue

        if ext != ".md" and not example_like:
            secret_scan(em, text, base, is_env, ext in KV_CONFIG_EXT)

        if ext in CODE_EXT:
            if "href" in low or "onclick" in low:
                for pat, label in DEAD_UI_PATTERNS:
                    for m in pat.finditer(text):
                        em("dead-ui", m.start(), label)
            if any(n in low for n in ("lorem", "changeme", "your", "coming soon", "replace", "insert", "foo@bar", "test@test")):
                for m in PLACEHOLDER_RE.finditer(text):
                    em("placeholder", m.start())

        if ext in LOGIC_EXT:
            for pat, label in INSECURE_PATTERNS:
                needles = INSECURE_NEEDLES.get(label)
                if needles and not any(n in low for n in needles):
                    continue
                for m in pat.finditer(text):
                    n = em.li.line_no(m.start())
                    if em.li.line_text(n).lstrip().startswith(("#", "//", "*", "/*")):
                        continue
                    em("insecure", m.start(), label)
            if any(n in low for n in ("notimplemented", "not implemented", "unimplemented", "todo", "fatalerror", "panic(")):
                for pat, label, sev in STUB_PATTERNS:
                    for m in pat.finditer(text):
                        em("stubs", m.start(), label, sev)
            if any(n in low for n in ("except", "catch", "err != nil", ", _")):
                for pat, label in SWALLOW_PATTERNS:
                    for m in pat.finditer(text):
                        em("swallowed", m.start(), label)
            if ext == ".py":
                for m in PY_STUB_RE.finditer(text):
                    em("stubs", m.start(), f"Python def '{m.group(1)}' with only pass/...", "medium")
            if "env" in low:
                for pat in ENV_USE_PATTERNS:
                    for m in pat.finditer(text):
                        name = m.group(1)
                        if name not in ENV_BUILTINS and name not in env_first:
                            env_first[name] = (rel, em.li.line_no(m.start()))
            if ext in (".js", ".jsx", ".ts", ".tsx", ".py", ".vue", ".svelte", ".php") and any(
                    n in low for n in ("console.log", "debugger", "print(", "pdb", "breakpoint", "var_dump", "dd(")):
                c = len(DEBUG_RE.findall(text))
                if c >= 3:
                    debug_counts[rel] = c
            if args.duplicates:
                window = []
                for i, line in enumerate(text.splitlines(), 1):
                    s = re.sub(r"\s+", " ", line.strip())
                    if len(s) > 25 and not s.startswith(("import ", "from ", "#", "//", "*", "using ", "package ", "}", "{", "@")):
                        window.append((i, s))
                        if len(window) >= 6:
                            w = window[-6:]
                            dup_index[hashlib.md5("|".join(x[1] for x in w).encode()).hexdigest()].add((rel, w[0][0]))
                    else:
                        window = []

    documented = set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", "\n".join(doc_parts)))
    for name, (r, n) in sorted(env_first.items()):
        if name not in documented:
            F.add("env-undocumented", f"{r}:{n}", f"{name} is read but not in README/.env.example/compose")
    for f, c in debug_counts.most_common():
        F.add("debug", f, f"{c} debug statements")
    for rel, n in sorted(line_counts.items(), key=lambda kv: -kv[1]):
        if n > 800 and os.path.splitext(rel)[1].lower() in LOGIC_EXT and not is_test_path(rel):
            F.add("large-files", rel, f"{n} lines")

    if not args.fast and not only_file:
        for rel in src_files:
            stem = os.path.splitext(os.path.basename(rel))[0]
            segs = set(rel.split("/")[:-1])
            if (stem.lower() in ENTRY_STEMS or len(stem) < 4 or stem.startswith("_") or segs & ORPHAN_SKIP_SEGMENTS
                    or not re.fullmatch(r"[A-Za-z_]\w+", stem) or rules.gf_match(rel, "orphans")):
                continue
            if df.get(stem, 0) - (1 if rel in self_mention else 0) <= 0:
                F.add("orphans", rel, f"'{stem}' is not referenced by any other source file")

    if args.duplicates:
        seen_pairs = set()
        for locs in dup_index.values():
            files = {f for f, _ in locs}
            if len(files) >= 2:
                key = tuple(sorted(files))
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                first = sorted(locs)[:3]
                F.add("duplicates", f"{first[0][0]}:{first[0][1]}",
                      "similar 6-line block also in " + ", ".join(f"{a}:{b}" for a, b in first[1:]))

    tracked = None if (args.no_git or only_file) else git_tracked(root)
    candidates = {r for r in rels if is_sensitive_file(r, root)}
    if tracked:
        candidates |= {t for t in tracked if SENSITIVE_NAME_RE.search(t) and is_sensitive_file(t, root)}
    for c in sorted(candidates):
        if rules.gf_match(c, "secrets"):
            continue
        if tracked is not None and c in tracked:
            F.add("secrets", c, "sensitive file is TRACKED by git (committed); rotate anything inside and untrack it")
        elif not only_file:
            F.add("secrets", c, "sensitive file is present and not excluded by .gitignore")

    missing = []
    if not only_file:
        def has(*names):
            return any(n.lower() in basenames for n in names)

        def has_path(prefix):
            return any(p.startswith(prefix) for p in rel_set)

        if not has("readme.md", "readme", "readme.rst", "readme.txt"):
            missing.append("README")
        else:
            for r in rels:
                if os.path.basename(r).lower().startswith("readme") and "/" not in r:
                    t = read_text(os.path.join(root, r)) or ""
                    if len(t.strip()) < 400:
                        missing.append("README is very short (<400 chars): add install/run/test/usage")
                    elif not re.search(r"install|setup|getting started|usage|quick ?start", t.lower()):
                        missing.append("README has no install/usage section")
                    break
        if not has("license", "license.md", "license.txt", "copying"):
            missing.append("LICENSE")
        if os.path.isdir(os.path.join(root, ".git")) and not has(".gitignore"):
            missing.append(".gitignore")
        if not (has_path(".github/workflows") or has(".gitlab-ci.yml", "jenkinsfile", ".travis.yml", "azure-pipelines.yml") or has_path(".circleci")):
            missing.append("CI configuration (no workflow files found)")
        if code_files and not test_files:
            missing.append("tests (no test files found)")
        if env_first and not has(".env.example", ".env.sample", ".env.template", "env.example"):
            missing.append(".env.example (env vars are used)")
        if "Node/JS" in manifests and not has("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"):
            missing.append("JS lockfile")
        if "Python" in manifests and not has("poetry.lock", "pipfile.lock", "uv.lock"):
            req = [read_text(os.path.join(root, r)) or "" for r in rels if os.path.basename(r) == "requirements.txt"]
            if not req or any(l.strip() and not l.startswith(("#", "-")) and "==" not in l for t in req for l in t.splitlines()):
                missing.append("pinned Python dependencies (no lock file / unpinned requirements)")
        if "Docker" in frameworks and not has(".dockerignore"):
            missing.append(".dockerignore")
        if len(code_files) > 30:
            for name, label in (("contributing.md", "CONTRIBUTING"), ("changelog.md", "CHANGELOG")):
                if not has(name, name.replace(".md", "")):
                    missing.append(f"{label} (optional, larger project)")
        if len(code_files) > 60 and not has("security.md"):
            missing.append("SECURITY.md (optional)")
        if code_files and not has(".editorconfig") and not any(
                k in b for b in basenames for k in ("eslint", "prettier", "ruff", "flake8", "rustfmt", "golangci", "biome", "stylelint")
        ) and not ({"pyproject.toml", "setup.cfg", "tox.ini"} & basenames):
            missing.append("linter/formatter configuration")
        if "Node/JS" in manifests and not has(".nvmrc", ".node-version", ".tool-versions") and not any(
                "engines" in (read_text(os.path.join(root, r)) or "") for r in rels if os.path.basename(r) == "package.json"):
            missing.append("Node version pin (.nvmrc or engines)")
        if tracked is not None and not args.no_git:
            out = run_git(root, "branch", "--no-merged")
            for b in [x.strip().lstrip("* ").strip() for x in (out or "").splitlines() if x.strip()][:10]:
                ahead = (run_git(root, "rev-list", "--count", f"HEAD..{b}") or "?").strip()
                F.add("git", f"branch:{b}", f"{ahead} commit(s) not merged into the current branch")

    if args.write_baseline:
        with open(args.write_baseline, "w", encoding="utf-8") as fh:
            json.dump({"version": 1, "fingerprints": sorted({x["fingerprint"] for x in F.items})}, fh, indent=2)
        print(f"wrote baseline with {len({x['fingerprint'] for x in F.items})} leads to {args.write_baseline}", file=sys.stderr)

    ratio = (len(test_files) / len(src_files)) if src_files else 0.0
    items = [x for x in F.items if SEV_ORDER[x["severity"]] <= min_sev and (not only or x["category"] in only)
             and x["fingerprint"] not in baseline]
    grouped = defaultdict(list)
    for x in items:
        grouped[x["category"]].append(x)
    sev_totals = Counter(x["severity"] for x in items)
    code = 1 if args.fail_on and any(SEV_ORDER[x["severity"]] <= SEV_ORDER[args.fail_on] for x in items) else 0

    result = {
        "schema_version": SCHEMA_VERSION,
        "root": root, "file_count": len(rels), "top_extensions": ext_counts.most_common(8),
        "manifests": manifests, "framework_hints": frameworks, "source_files": len(src_files),
        "test_files": len(test_files), "test_to_source_ratio": round(ratio, 2),
        "missing_standard_files": missing, "severity_totals": dict(sev_totals),
        "category_counts": {k: len(v) for k, v in grouped.items()}, "findings": items,
        "meta": {"truncated": truncated, "git_used": tracked is not None, "single_file": bool(only_file),
                 "generated_files_skipped": generated_skipped, "baseline_applied": bool(baseline)},
    }
    if args.sarif:
        print(json.dumps(to_sarif(items), indent=2))
        sys.exit(code)
    if args.json:
        print(json.dumps(result, indent=2))
        sys.exit(code)

    n = args.max_per_category
    ordered = sorted(grouped, key=lambda c: (SEV_ORDER[CATEGORIES[c][0]], -len(grouped[c])))
    if args.markdown:
        print(f"# Gap scan leads: `{os.path.basename(root)}`\n")
        print(f"- Files: {len(rels)} | Source: {len(src_files)} | Tests: {len(test_files)} (ratio {ratio:.2f})")
        if frameworks:
            print(f"- Hints: {', '.join(frameworks)}")
        print(f"- Leads by severity: high {sev_totals.get('high', 0)}, medium {sev_totals.get('medium', 0)}, low {sev_totals.get('low', 0)}\n")
        print("## Missing standard files / setup\n")
        for m in missing or ["(none detected)"]:
            print(f"- {m}")
        for c in ordered:
            print(f"\n## {CATEGORIES[c][1]} [{len(grouped[c])}]\n")
            for x in grouped[c][:n]:
                print(f"- ({x['severity']}) `{x['location']}` {x['detail']}")
            if len(grouped[c]) > n:
                print(f"- ... {len(grouped[c]) - n} more")
        print("\n> Leads from pattern matching. Verify before reporting.")
        sys.exit(code)

    print(f"GAP SCAN: {path}")
    print("=" * 72)
    print(f"Files: {len(rels)}   Source: {len(src_files)}   Tests: {len(test_files)} (ratio {ratio:.2f})" + ("   [PARTIAL: --max-files]" if truncated else ""))
    if manifests:
        print("Ecosystems:", ", ".join(manifests))
    if frameworks:
        print("Framework / type hints:", ", ".join(frameworks))
    print("Top extensions:", ", ".join(f"{e or '(none)'}:{c}" for e, c in ext_counts.most_common(6)))
    print(f"Leads: {sev_totals.get('high', 0)} high, {sev_totals.get('medium', 0)} medium, {sev_totals.get('low', 0)} low"
          + (f"   (skipped {generated_skipped} minified/generated files)" if generated_skipped else "")
          + ("   (baseline applied)" if baseline else ""))
    print()
    if not only_file:
        print("MISSING STANDARD FILES / SETUP")
        for m in missing or ["(none detected)"]:
            print("  -", m)
        print()
    for c in ordered:
        print(f"[{CATEGORIES[c][0].upper()}] {CATEGORIES[c][1].upper()}  ({len(grouped[c])})")
        for x in grouped[c][:n]:
            tag = f"({x['severity']}) " if x["severity"] != CATEGORIES[c][0] else ""
            print(f"  - {x['location']}  {tag}{x['detail']}")
        if len(grouped[c]) > n:
            print(f"  ... {len(grouped[c]) - n} more (use --json for all, or raise --max-per-category)")
        print()
    if not items:
        print("No pattern-based leads found at this severity.\n")
    print("NOTE: leads come from pattern matching. Verify each one before reporting it as a gap.")
    sys.exit(code)


if __name__ == "__main__":
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (AttributeError, ValueError):
        pass
    main()
