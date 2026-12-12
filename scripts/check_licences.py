#!/usr/bin/env python3
"""Licence check for every Python and JavaScript dependency (document 05).

Fails (exit 1) when a locked dependency's licence is not on the allowed list in
ops/licence-allowlist.toml and the package is not listed, with that licence,
in ops/licence-exceptions.toml. Standard library only (Python 3.11+).

Sources:
  Python  backend/uv.lock names every locked package; licence metadata is read
          from the environment `uv sync --locked` installed (backend/.venv).
          PEP 639 License-Expression first, then trove classifiers, then a
          short License field. Locked packages not installed on this platform
          (environment markers) are listed but cannot be checked here.
  JS      `pnpm licenses list --json` in frontend/ (all dependency groups),
          which reads the installed node_modules from pnpm-lock.yaml.

Usage:
  python3 scripts/check_licences.py [--python-venv backend/.venv]
      [--uv-lock backend/uv.lock] [--pnpm-dir frontend] [--skip-python]
      [--skip-js]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# --------------------------------------------------------------------------
# Policy
# --------------------------------------------------------------------------


@dataclass
class Policy:
    allowed: dict[str, str]  # SPDX id -> category
    forbidden: set[str]
    aliases: dict[str, str]
    classifiers: dict[str, str]
    exceptions: dict[tuple[str, str], dict] = field(default_factory=dict)

    @classmethod
    def load(cls, allowlist: Path, exceptions: Path) -> "Policy":
        cfg = tomllib.loads(allowlist.read_text())
        allowed = {}
        for category in ("permissive", "weak_copyleft_unchanged", "network_copyleft"):
            for lic in cfg.get(category, []):
                allowed[lic] = category
        exc = {}
        if exceptions.exists():
            for entry in tomllib.loads(exceptions.read_text()).get("exception", []):
                missing = {"ecosystem", "package", "licence", "reason", "approval"} - entry.keys()
                if missing:
                    sys.exit(f"{exceptions}: exception {entry} lacks {sorted(missing)}")
                key = (entry["ecosystem"], entry["package"].lower())
                exc[key] = entry
        return cls(
            allowed=allowed,
            forbidden=set(cfg.get("forbidden", [])),
            aliases={k.lower(): v for k, v in cfg.get("aliases", {}).items()},
            classifiers=cfg.get("classifiers", {}),
            exceptions=exc,
        )

    def knows(self, ident: str) -> bool:
        """True when a free-text licence field names one licence this policy recognises."""
        lic = self.normalise(ident)
        return lic in self.allowed or lic in self.forbidden or lic.lower() in self.aliases

    def normalise(self, ident: str) -> str:
        ident = ident.strip()
        return self.aliases.get(ident.lower(), ident)


# --------------------------------------------------------------------------
# SPDX expressions: OR passes if any branch passes, AND needs every branch.
# "X WITH exception" is judged on X alone.
# --------------------------------------------------------------------------

TOKEN = re.compile(r"\s*(\(|\)|\bAND\b|\bOR\b|\bWITH\b|[^\s()]+)", re.IGNORECASE)


def tokenize(expr: str) -> list[str]:
    tokens, pos = [], 0
    expr = expr.strip()
    while pos < len(expr):
        m = TOKEN.match(expr, pos)
        if not m:
            raise ValueError(expr)
        tokens.append(m.group(1))
        pos = m.end()
    return tokens


def evaluate(expr: str, policy: Policy) -> tuple[bool, list[str]]:
    """Return (allowed, licence ids that are not allowed)."""
    # Whole-string alias first: "Apache License 2.0" is not an expression.
    whole = policy.aliases.get(expr.strip().lower())
    if whole:
        expr = whole
    tokens = tokenize(expr)
    pos = 0

    def peek() -> str | None:
        return tokens[pos] if pos < len(tokens) else None

    def factor() -> tuple[bool, list[str]]:
        nonlocal pos
        tok = peek()
        if tok is None:
            raise ValueError(expr)
        pos += 1
        if tok == "(":
            result = disjunction()
            if peek() != ")":
                raise ValueError(expr)
            pos += 1
            return result
        lic = policy.normalise(tok)
        if (peek() or "").upper() == "WITH":
            pos += 2  # skip the exception id
        ok = lic in policy.allowed and lic not in policy.forbidden
        return ok, [] if ok else [lic]

    def conjunction() -> tuple[bool, list[str]]:
        nonlocal pos
        ok, bad = factor()
        while (peek() or "").upper() == "AND":
            pos += 1
            ok2, bad2 = factor()
            ok, bad = ok and ok2, bad + bad2
        return ok, bad

    def disjunction() -> tuple[bool, list[str]]:
        nonlocal pos
        ok, bad = conjunction()
        while (peek() or "").upper() == "OR":
            pos += 1
            ok2, bad2 = conjunction()
            ok, bad = ok or ok2, [] if (ok or ok2) else bad + bad2
        return ok, bad

    result = disjunction()
    if pos != len(tokens):
        raise ValueError(expr)
    return result


# --------------------------------------------------------------------------
# Collectors
# --------------------------------------------------------------------------


@dataclass
class Component:
    ecosystem: str
    name: str
    version: str
    licence: str  # SPDX expression, or "" when none could be read
    source: str  # where the licence came from
    scope: str = ""  # "runtime" (shipped in an image) or "dev" (build and CI tools)


def python_components(venv: Path, uv_lock: Path, policy: Policy) -> tuple[list[Component], list[str]]:
    site = sorted(venv.glob("lib/python*/site-packages"))
    if not site:
        sys.exit(f"No site-packages under {venv}; run `uv sync --locked` in backend/ first")
    installed = {}
    for dist in metadata.distributions(path=[str(p) for p in site]):
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        installed[name] = dist

    lock = tomllib.loads(uv_lock.read_text())
    runtime = python_runtime_set(lock)
    comps, not_installed = [], []
    for pkg in lock.get("package", []):
        source = pkg.get("source", {})
        if "virtual" in source or "editable" in source:
            continue  # the project itself
        name = re.sub(r"[-_.]+", "-", pkg["name"]).lower()
        dist = installed.get(name)
        if dist is None:
            not_installed.append(f"{pkg['name']} {pkg.get('version', '')}")
            continue
        md = dist.metadata
        licence, src = "", ""
        short = (md.get("License") or "").strip()
        mapped = [
            policy.classifiers.get(c, "LicenseRef-" + re.sub(r"[^A-Za-z0-9.]+", "-", c.split("::")[-1].strip()))
            for c in md.get_all("Classifier") or []
            if c.startswith("License ::") and c != "License :: OSI Approved"
        ]
        if md.get("License-Expression"):  # PEP 639: authoritative
            licence, src = md["License-Expression"], "License-Expression"
        elif short and "\n" not in short and policy.knows(short):
            licence, src = policy.normalise(short), "License field"
        elif mapped:
            # Conservative: every licence classifier must be allowed.
            licence, src = " AND ".join(sorted(set(mapped))), "classifiers"
        elif short and "\n" not in short and len(short) < 80:
            licence, src = short, "License field"
        scope = "runtime" if name in runtime else "dev"
        comps.append(Component("python", pkg["name"], pkg.get("version", ""), licence, src, scope))
    return comps, not_installed


def python_runtime_set(lock: dict) -> set[str]:
    """Names reachable from the project's runtime dependencies (not dev groups)."""
    norm = lambda n: re.sub(r"[-_.]+", "-", n).lower()  # noqa: E731
    pkgs = {norm(p["name"]): p for p in lock.get("package", [])}
    root = next((p for p in lock.get("package", []) if "virtual" in p.get("source", {})), None)
    if root is None:
        return set(pkgs)
    seen: set[tuple[str, str]] = set()
    stack = [(norm(d["name"]), tuple(d.get("extra", []))) for d in root.get("dependencies", [])]
    while stack:
        name, extras = stack.pop()
        for key in [(name, "")] + [(name, e) for e in extras]:
            if key in seen:
                continue
            seen.add(key)
            pkg = pkgs.get(name, {})
            deps = pkg.get("dependencies", []) if not key[1] else pkg.get("optional-dependencies", {}).get(key[1], [])
            stack += [(norm(d["name"]), tuple(d.get("extra", []))) for d in deps]
    return {n for n, _ in seen}


def pnpm_licences(pnpm_dir: Path, *flags: str) -> dict:
    out = subprocess.run(
        ["pnpm", "licenses", "list", "--json", *flags],
        cwd=pnpm_dir, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def js_components(pnpm_dir: Path) -> list[Component]:
    everything = pnpm_licences(pnpm_dir)
    runtime = {p["name"] for pkgs in pnpm_licences(pnpm_dir, "--prod").values() for p in pkgs}
    comps = []
    for licence, pkgs in everything.items():
        for p in pkgs:
            lic = "" if licence.lower() in ("unknown", "unlicensed") else licence
            scope = "runtime" if p["name"] in runtime else "dev"
            comps.append(Component("npm", p["name"], ", ".join(p.get("versions", [])), lic, "package.json", scope))
    return comps


# --------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allowlist", type=Path, default=ROOT / "ops/licence-allowlist.toml")
    ap.add_argument("--exceptions", type=Path, default=ROOT / "ops/licence-exceptions.toml")
    ap.add_argument("--python-venv", type=Path, default=ROOT / "backend/.venv")
    ap.add_argument("--uv-lock", type=Path, default=ROOT / "backend/uv.lock")
    ap.add_argument("--pnpm-dir", type=Path, default=ROOT / "frontend")
    ap.add_argument("--skip-python", action="store_true")
    ap.add_argument("--skip-js", action="store_true")
    args = ap.parse_args()

    policy = Policy.load(args.allowlist, args.exceptions)
    comps: list[Component] = []
    not_installed: list[str] = []
    if not args.skip_python:
        py, not_installed = python_components(args.python_venv, args.uv_lock, policy)
        comps += py
    if not args.skip_js:
        comps += js_components(args.pnpm_dir)

    violations, excepted, used_exceptions = [], [], set()
    counts: dict[str, int] = {}
    for c in comps:
        counts[c.ecosystem] = counts.get(c.ecosystem, 0) + 1
        if not c.licence:
            ok, bad = False, ["no licence metadata"]
        else:
            try:
                ok, bad = evaluate(c.licence, policy)
            except ValueError:
                ok, bad = False, [f"unparseable: {c.licence}"]
        if ok:
            continue
        exc = policy.exceptions.get((c.ecosystem, c.name.lower()))
        forbidden = any(b in policy.forbidden for b in bad)
        if exc and exc["licence"] == c.licence and not forbidden:
            excepted.append((c, exc))
            used_exceptions.add((c.ecosystem, c.name.lower()))
            continue
        violations.append((c, bad, forbidden))

    print("Licence check (document 05 allowed list: ops/licence-allowlist.toml)")
    print("  checked: " + ", ".join(f"{n} {e} packages" for e, n in sorted(counts.items())))
    if not_installed:
        print(f"  locked but not installed on this platform, not checked: {', '.join(not_installed)}")

    if excepted:
        print(f"\nExceptions applied ({len(excepted)}), from {args.exceptions.relative_to(ROOT)}:")
        for c, exc in sorted(excepted, key=lambda x: (x[0].ecosystem, x[0].name)):
            print(f"  {c.ecosystem:6} {c.name} {c.version} ({c.scope}): {c.licence}  [{exc['approval']}]")

    stale = set(policy.exceptions) - used_exceptions
    if stale and not (args.skip_python or args.skip_js):
        print("\nUnused exceptions (remove them, or the licence changed):")
        for eco, name in sorted(stale):
            print(f"  {eco:6} {name}")

    if violations:
        print(f"\nFAIL: {len(violations)} package(s) with a licence not on the allowed list:")
        for c, bad, forbidden in sorted(violations, key=lambda x: (x[0].ecosystem, x[0].name)):
            tag = "FORBIDDEN " if forbidden else ""
            print(f"  {c.ecosystem:6} {c.name} {c.version} ({c.scope}): {tag}{c.licence or '-'} [{c.source}]; not allowed: {', '.join(bad)}")
        print("\nReplace the package, or get Group Legal approval (TD2) and record it in ops/licence-exceptions.toml.")
        return 1
    print("\nOK: every dependency's licence is on the allowed list or has a recorded exception.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
