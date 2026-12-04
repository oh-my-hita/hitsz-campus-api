"""Zero-dependency PII & credential hygiene scanner for hitsz-campus-api."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]

# Explicitly synthetic placeholders allowed in docs, specs, fixtures, and tests.
ALLOWED_PHONE_PLACEHOLDERS = {"13800000000", "13900000000"}
ALLOWED_STUDENT_PREFIXES = ("20260000", "20250000")
ALLOWED_ID_CARD_PLACEHOLDERS = {"440300200001010000", "110101200001010000"}

# Patterns designed to catch accidental leaks of real credentials, cookies, or PII.
SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        "Potential real JWT credential",
        re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\b"),
    ),
    (
        "Potential real GitHub personal credential",
        re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    ),
    (
        "Potential private key block",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    ),
    (
        "Potential hardcoded credential constant assignment",
        re.compile(r"\b[A-Z][A-Z0-9_]*_(?:SECRET|TOKEN|API_KEY)\s*=\s*['\"][^'\"]{8,}['\"]"),
    ),
    (
        "Potential real CASTGC ticket cookie",
        re.compile(r"\bCASTGC=TGT-[A-Za-z0-9-]{16,}"),
    ),
    (
        "Potential real JSESSIONID hex cookie",
        re.compile(r"\bJSESSIONID=[A-Fa-f0-9]{24,}\b"),
    ),
    (
        "Potential real synjones-auth bearer token",
        re.compile(r"(?i)synjones-auth\s*[:=]\s*['\"]?bearer\s+(?!example-|placeholder)[A-Za-z0-9._-]{24,}"),
    ),
    (
        "Potential real mainland China mobile number",
        re.compile(r"(?<!\d)(1[3-9]\d{9})(?!\d)"),
    ),
    (
        "Potential real mainland China resident ID number",
        re.compile(r"(?<!\d)([1-8]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx])(?!\d)"),
    ),
    (
        "Potential real HITSZ student ID (non-synthetic)",
        re.compile(r"(?<!\d)(20(?:1\d|2[0-5])\d{6})(?!\d)"),
    ),
]

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}
TEXT_EXTENSIONS = {
    ".md", ".json", ".py", ".mjs", ".js", ".ts", ".kt", ".yml", ".yaml", ".txt", ".gitignore", ""
}


def iter_all_files() -> Iterable[Path]:
    for path in REPO_ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        yield path


def iter_staged_files() -> Iterable[Path]:
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    for line in proc.stdout.splitlines():
        candidate = REPO_ROOT / line.strip()
        if candidate.is_file():
            yield candidate


def scan_file(path: Path) -> List[str]:
    findings: List[str] = []
    rel = path.relative_to(REPO_ROOT).as_posix()
    # Skip scanning regex definitions inside this scanner itself.
    if rel == "scripts/verify_no_pii.py":
        return findings

    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return findings

    for line_no, line in enumerate(content.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(line):
                matched = match.group(1) if match.lastindex else match.group(0)
                if label.endswith("mobile number") and matched in ALLOWED_PHONE_PLACEHOLDERS:
                    continue
                if label.endswith("resident ID number") and matched in ALLOWED_ID_CARD_PLACEHOLDERS:
                    continue
                if label.endswith("(non-synthetic)") and matched.startswith(ALLOWED_STUDENT_PREFIXES):
                    continue
                findings.append(f"{rel}:{line_no}: {label}")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify zero PII and zero secrets in repository files.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Scan all repository text files.")
    group.add_argument("--staged", action="store_true", help="Scan only git staged files.")
    args = parser.parse_args()

    files = list(iter_staged_files() if args.staged else iter_all_files())
    findings: List[str] = []
    for path in files:
        findings.extend(scan_file(path))

    if findings:
        print("PRIVACY / SECRET SCAN FAILED:", file=sys.stderr)
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(f"OK: scanned {len(files)} files with zero PII or secret findings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
