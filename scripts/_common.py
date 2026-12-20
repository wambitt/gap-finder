# gapfinder: ignore-file
"""Shared helpers for the gap-finder scripts (not meant to be run directly)."""
import sys

if sys.version_info < (3, 8):
    raise SystemExit("gap-finder scripts need Python 3.8 or newer (run them with python3).")

import bisect
import fnmatch
import os
import re
import shutil
import subprocess

IGNORE_DIRS = {
    "node_modules", "venv", ".venv", "env", "__pycache__", "dist", "build", ".next", ".nuxt",
    "target", "vendor", ".idea", ".vscode", "coverage", ".tox", ".mypy_cache", ".pytest_cache",
    "site-packages", ".gradle", "Pods", ".terraform", "bower_components", ".cache", "out",
    ".svelte-kit", ".turbo", ".parcel-cache", "migrations", "__snapshots__", "fixtures",
}
IGNORE_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock",
    "Gemfile.lock", "composer.lock", "go.sum", "Pipfile.lock", "uv.lock", "bun.lockb",
}
MAX_BYTES = 800_000

# Suppression markers (put in a comment on the line, or in the first 30 lines of a file).
INLINE_IGNORE = "gapfinder: ignore"
FILE_IGNORE = "gapfinder: ignore-file"


def read_text(path):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return None


def is_test_path(rel):
    low = "/" + rel.lower().replace("\\", "/")
    base = os.path.basename(low)
    return (
        "/test/" in low or "/tests/" in low or "/__tests__/" in low or "/spec/" in low or "/e2e/" in low
        or base.startswith("test_") or base.endswith("_test.py") or base.endswith("_test.go")
        or ".test." in base or ".spec." in base or base.endswith("test.java") or base.endswith("tests.cs")
        or base.endswith("_spec.rb")
    )


class IgnoreRules:
    """Root .gitignore (approximate) plus .gapfinderignore.

    .gapfinderignore format, one rule per line:
        path-or-glob                 # skip entirely
        path-or-glob cat1,cat2       # skip only for those finding categories
    """

    def __init__(self, root, use_gitignore=True):
        self.git_rules = []
        self.gf_rules = []
        if use_gitignore:
            t = read_text(os.path.join(root, ".gitignore"))
            if t:
                self._parse_git(t)
        t = read_text(os.path.join(root, ".gapfinderignore"))
        if t:
            self._parse_gf(t)

    def _parse_git(self, text):
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            neg = line.startswith("!")
            if neg:
                line = line[1:]
            dir_only = line.endswith("/")
            line = line.rstrip("/")
            anchored = line.startswith("/") or "/" in line
            line = line.lstrip("/")
            if line:
                self.git_rules.append((line, neg, dir_only, anchored))

    def _parse_gf(self, text):
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            glob = parts[0].rstrip("/")
            cats = set(parts[1].split(",")) if len(parts) > 1 else None
            self.gf_rules.append((glob, cats))

    @staticmethod
    def _git_match(pat, dir_only, anchored, parts, is_dir):
        if anchored:
            for i in range(len(parts)):
                cand = "/".join(parts[: i + 1])
                if fnmatch.fnmatch(cand, pat):
                    if dir_only and i == len(parts) - 1 and not is_dir:
                        continue
                    return True
            return False
        for i, part in enumerate(parts):
            if fnmatch.fnmatch(part, pat):
                if dir_only and i == len(parts) - 1 and not is_dir:
                    continue
                return True
        return False

    def git_ignored(self, rel, is_dir=False):
        parts = rel.split("/")
        ignored = False
        for pat, neg, dir_only, anchored in self.git_rules:
            if self._git_match(pat, dir_only, anchored, parts, is_dir):
                ignored = not neg
        return ignored

    def gf_match(self, rel, category=None):
        for glob, cats in self.gf_rules:
            hit = (fnmatch.fnmatch(rel, glob) or rel.startswith(glob + "/")
                   or fnmatch.fnmatch(os.path.basename(rel), glob))
            if hit and (cats is None or (category is not None and category in cats)):
                return True
        return False

    def skip_path(self, rel, is_dir=False):
        return self.git_ignored(rel, is_dir) or self.gf_match(rel, None)


def walk(root, extra_exclude=(), rules=None, only_file=None):
    """Yield file paths under root, honoring built-in ignores, excludes, and rules."""
    if only_file:
        yield only_file
        return
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
        rel_dir = "" if rel_dir == "." else rel_dir
        keep = []
        for d in sorted(dirnames):
            rd = f"{rel_dir}/{d}" if rel_dir else d
            if d in IGNORE_DIRS or d == ".git":
                continue
            if any(rd == x or rd.startswith(x + "/") for x in extra_exclude):
                continue
            if rules and rules.skip_path(rd, True):
                continue
            keep.append(d)
        dirnames[:] = keep
        for fn in sorted(filenames):
            if fn in IGNORE_FILES:
                continue
            rf = f"{rel_dir}/{fn}" if rel_dir else fn
            if rules and rules.skip_path(rf):
                continue
            yield os.path.join(dirpath, fn)


class LineIndex:
    """Map character offsets in a text to 1-based line numbers."""

    def __init__(self, text):
        self.text = text
        self.starts = [0] + [m.end() for m in re.finditer("\n", text)]

    def line_no(self, pos):
        return bisect.bisect_right(self.starts, pos)

    def line_text(self, n):
        start = self.starts[n - 1]
        end = self.starts[n] - 1 if n < len(self.starts) else len(self.text)
        return self.text[start:end]


def run_git(root, *args, timeout=20):
    if not shutil.which("git"):
        return None
    try:
        r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=timeout)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def is_git_repo(root):
    return os.path.exists(os.path.join(root, ".git"))


def git_tracked(root):
    """Set of tracked relative paths, or None if unavailable."""
    if not is_git_repo(root):
        return None
    out = run_git(root, "ls-files", "-z")
    if out is None:
        return None
    return {x for x in out.split("\0") if x}
