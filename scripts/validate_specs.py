"""Zero-dependency OpenAPI 3.1 & anonymized fixtures validator."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, List, Set

REPO_ROOT = Path(__file__).resolve().parents[1]
OPENAPI_DIR = REPO_ROOT / "openapi"
FIXTURES_DIR = REPO_ROOT / "fixtures"
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def resolve_pointer(doc: Any, pointer: str) -> bool:
    if not pointer.startswith("#/"):
        return False
    cur = doc
    for raw_part in pointer[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False
    return True


def collect_refs(node: Any, refs: Set[str]) -> None:
    if isinstance(node, dict):
        if "$ref" in node and isinstance(node["$ref"], str):
            refs.add(node["$ref"])
        for value in node.values():
            collect_refs(value, refs)
    elif isinstance(node, list):
        for item in node:
            collect_refs(item, refs)


def validate_openapi_file(path: Path) -> List[str]:
    errors: List[str] = []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"{path.name}: invalid JSON ({exc})"]

    if not isinstance(doc, dict):
        return [f"{path.name}: root must be an object"]
    version = doc.get("openapi", "")
    if not isinstance(version, str) or not version.startswith("3.1."):
        errors.append(f"{path.name}: openapi version must be 3.1.x (got {version!r})")

    info = doc.get("info")
    if not isinstance(info, dict) or not info.get("title") or not info.get("version"):
        errors.append(f"{path.name}: info.title and info.version are required")

    servers = doc.get("servers")
    if not isinstance(servers, list) or not servers:
        errors.append(f"{path.name}: at least one server must be declared")

    paths = doc.get("paths")
    if not isinstance(paths, dict) or not paths:
        errors.append(f"{path.name}: paths must be a non-empty object")
    else:
        for route, item in paths.items():
            if not route.startswith("/"):
                errors.append(f"{path.name}: path {route!r} must start with '/'")
            if not isinstance(item, dict):
                errors.append(f"{path.name}: path {route!r} must map to an object")
                continue
            ops = [m for m in item if m in HTTP_METHODS]
            if not ops:
                errors.append(f"{path.name}: path {route!r} has no HTTP operations")
            for method in ops:
                op = item[method]
                if not isinstance(op, dict):
                    errors.append(f"{path.name}: {method.upper()} {route} must be an object")
                    continue
                if not op.get("summary"):
                    errors.append(f"{path.name}: {method.upper()} {route} missing summary")
                responses = op.get("responses")
                if not isinstance(responses, dict) or not responses:
                    errors.append(f"{path.name}: {method.upper()} {route} missing responses")

    refs: Set[str] = set()
    collect_refs(doc, refs)
    for ref in sorted(refs):
        if not resolve_pointer(doc, ref):
            errors.append(f"{path.name}: broken $ref {ref!r}")

    return errors


def validate_fixtures() -> List[str]:
    errors: List[str] = []
    fixture_files = sorted(FIXTURES_DIR.glob("*.json"))
    if not fixture_files:
        return ["fixtures/: no JSON fixture files found"]
    for path in fixture_files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, (dict, list)):
                errors.append(f"fixtures/{path.name}: root must be object or array")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"fixtures/{path.name}: invalid JSON ({exc})")
    return errors


def main() -> int:
    spec_files = sorted(OPENAPI_DIR.glob("*.openapi.json"))
    if not spec_files:
        print("ERROR: no openapi/*.openapi.json files found", file=sys.stderr)
        return 1

    all_errors: List[str] = []
    total_paths = 0
    for spec in spec_files:
        errs = validate_openapi_file(spec)
        all_errors.extend(errs)
        if not errs:
            doc = json.loads(spec.read_text(encoding="utf-8"))
            total_paths += len(doc.get("paths", {}))

    all_errors.extend(validate_fixtures())

    if all_errors:
        print("VALIDATION FAILED:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    fixture_count = len(list(FIXTURES_DIR.glob("*.json")))
    print(f"OK: validated {len(spec_files)} OpenAPI 3.1 specs ({total_paths} paths) and {fixture_count} fixtures.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
