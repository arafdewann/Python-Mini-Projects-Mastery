"""Looks for passwords and API keys left in code, before you push it to GitHub.

Run it:  python SecretScanner/SecretScanner.py path/to/project
It never prints the whole key. It exits with code 1 if it finds something,
so you can use it in a Git hook or a GitHub Action. It can miss things, and it
doesn't look at old commits.
"""
import argparse
import math
import re
import sys
from collections import Counter
from pathlib import Path

PATTERNS = {
    "Google API key": r"AIza[0-9A-Za-z_\-]{35}",
    "GitHub token": r"gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[0-9A-Za-z_]{60,}",
    "AWS access key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "Stripe live key": r"\b[sr]k_live_[0-9A-Za-z]{20,}",
    "Slack token": r"xox[abprs]-[0-9A-Za-z\-]{10,}",
    "Private key": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----",
    "Password in a link": r"\b[a-z][a-z0-9+]*://[^\s:/@\"']+:([^\s@/\"']{4,})@",
}
PATTERNS = {name: re.compile(pattern) for name, pattern in PATTERNS.items()}
# Things like  api_key = "..."  or  DB_PASSWORD=...
NAMED = re.compile(
    r"(?i)[\w\-]*(?:api_?key|secret|passw(?:or)?d|token)[\w\-]*[\"']?\s*(?:=|:)\s*[\"']?([^\s\"',;]{8,})"
)
PLACEHOLDER = re.compile(r"(?i)your|example|change|placeholder|dummy|xxxx|\*{3}|<|\{|\$|process\.env|os\.environ|getenv")
SKIP_FOLDERS = {".git", "node_modules", "venv", ".venv", "dist", "build", "__pycache__", ".next"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock"}


def randomness(text):
    """Shannon entropy. Real keys look random, normal words don't."""
    return -sum(n / len(text) * math.log2(n / len(text)) for n in Counter(text).values())


def hide(secret):
    """Show just enough to find it."""
    return secret[:4] + "*" * 8 if len(secret) > 8 else "*" * 8


def scan_line(line):
    """Return a list of (what it is, hidden value)."""
    found = []
    for name, pattern in PATTERNS.items():
        for match in pattern.finditer(line):
            secret = match.group(match.lastindex or 0)
            if not (match.lastindex and PLACEHOLDER.search(secret)):
                found.append((name, "PRIVATE KEY" if name == "Private key" else hide(secret)))
    if not found:
        for match in NAMED.finditer(line):
            secret = match.group(1)
            # Code like  token = get_token()  is not a secret.
            looks_like_code = re.search(r"[()\[\]]", secret) or re.fullmatch(r"[A-Za-z_]+(\.[A-Za-z_]+)*", secret)
            if not PLACEHOLDER.search(secret) and not looks_like_code and randomness(secret) > 2.8:
                found.append(("Possible secret", hide(secret)))
    return found


def files_in(folder):
    for path in sorted(folder.rglob("*")):
        inside = path.relative_to(folder)
        if SKIP_FOLDERS & set(inside.parts[:-1]) or path.name in SKIP_FILES or path.is_symlink():
            continue
        if path.is_file() and path.stat().st_size < 1_000_000:
            yield path


def scan(folder):
    """Return (file, line number, what it is, hidden value) for everything found."""
    results = []
    for path in files_in(folder):
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:2000]:  # a picture or a program, not text
            continue
        for number, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            if len(line) < 5000:
                results += [(path, number, name, value) for name, value in scan_line(line)]
    return results


def main():
    options = argparse.ArgumentParser(description="Find keys and passwords left in code")
    options.add_argument("folder", nargs="?", default=".", type=Path)
    folder = options.parse_args().folder
    if not folder.is_dir():
        options.error(f"{folder} is not a folder")
    results = scan(folder)
    for path, number, name, value in results:
        print(f"{path.relative_to(folder)}:{number}  {name}  {value}")
    if results:
        print(f"\nFound {len(results)}. Change each key first, then remove it from the code.")
        print("Deleting the line isn't enough, because old commits still have it.")
        return 1
    print("Nothing found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
