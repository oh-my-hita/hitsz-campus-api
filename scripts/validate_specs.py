"""Zero-dependency OpenAPI 3.1 contract & anonymized fixtures validator."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
OPENAPI_DIR = REPO_ROOT / "openapi"
FIXTURES_DIR = REPO_ROOT / "fixtures"
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
ALLOWED_PARAM_LOCATIONS = {"query", "path", "header", "cookie"}
ALLOWED_VERIFICATION_STATUSES = {
    "live-verified",
    "live-read-only",
    "static-js-extracted",
    "deprecated-reference",
}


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


def validate_openapi_file(path: Path) -> Tuple[List[str], int, Counter[str]]:
    errors: List[str] = []
    status_counts: Counter[str] = Counter()
    op_count = 0
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"{path.name}: invalid JSON ({exc})"], 0, status_counts

    if not isinstance(doc, dict):
        return [f"{path.name}: root must be an object"], 0, status_counts
    version = doc.get("openapi", "")
    if not isinstance(version, str) or not version.startswith("3.1."):
        errors.append(f"{path.name}: openapi version must be 3.1.x (got {version!r})")

    info = doc.get("info")
    if not isinstance(info, dict) or not info.get("title") or not info.get("version"):
        errors.append(f"{path.name}: info.title and info.version are required")

    servers = doc.get("servers")
    if not isinstance(servers, list) or not servers:
        errors.append(f"{path.name}: at least one server must be declared")

    declared_tags: Set[str] = set()
    raw_tags = doc.get("tags")
    if isinstance(raw_tags, list):
        for tag_obj in raw_tags:
            if isinstance(tag_obj, dict) and isinstance(tag_obj.get("name"), str) and tag_obj["name"]:
                declared_tags.add(tag_obj["name"])

    seen_op_ids: Set[str] = set()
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
                op_count += 1
                op = item[method]
                label = f"{path.name}: {method.upper()} {route}"
                if not isinstance(op, dict):
                    errors.append(f"{label} must be an object")
                    continue
                if not op.get("summary"):
                    errors.append(f"{label} missing summary")
                responses = op.get("responses")
                if not isinstance(responses, dict) or not responses:
                    errors.append(f"{label} missing responses")

                vstatus = op.get("x-verification-status")
                if vstatus not in ALLOWED_VERIFICATION_STATUSES:
                    errors.append(
                        f"{label} invalid or missing x-verification-status={vstatus!r} "
                        f"(expected one of {sorted(ALLOWED_VERIFICATION_STATUSES)})"
                    )
                else:
                    status_counts[vstatus] += 1

                op_id = op.get("operationId")
                if isinstance(op_id, str) and op_id:
                    if op_id in seen_op_ids:
                        errors.append(f"{label} duplicate operationId {op_id!r}")
                    seen_op_ids.add(op_id)

                op_tags = op.get("tags")
                if declared_tags and isinstance(op_tags, list):
                    for t in op_tags:
                        if t not in declared_tags:
                            errors.append(f"{label} references undeclared tag {t!r}")

                params = op.get("parameters")
                if isinstance(params, list):
                    for p in params:
                        if isinstance(p, dict) and "$ref" not in p:
                            if not p.get("name"):
                                errors.append(f"{label} parameter missing name")
                            if p.get("in") not in ALLOWED_PARAM_LOCATIONS:
                                errors.append(f"{label} parameter {p.get('name')!r} has invalid 'in'={p.get('in')!r}")

    refs: Set[str] = set()
    collect_refs(doc, refs)
    for ref in sorted(refs):
        if not resolve_pointer(doc, ref):
            errors.append(f"{path.name}: broken $ref {ref!r}")

    return errors, op_count, status_counts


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
            elif not data:
                errors.append(f"fixtures/{path.name}: fixture must not be empty")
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
    total_ops = 0
    total_status: Counter[str] = Counter()
    for spec in spec_files:
        errs, ops, st = validate_openapi_file(spec)
        all_errors.extend(errs)
        total_ops += ops
        total_status.update(st)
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
    status_summary = ", ".join(f"{k}={total_status[k]}" for k in sorted(total_status))
    print(
        f"OK: validated {len(spec_files)} OpenAPI 3.1 specs ({total_paths} paths, {total_ops} ops; {status_summary}) "
        f"and {fixture_count} fixtures."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
