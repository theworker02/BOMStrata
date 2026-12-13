"""Track side-by-side component versions across CycloneDX exports."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def inventory(path: Path) -> dict:
    doc = json.loads(path.read_text(encoding="utf8"))
    if doc["bomFormat"] != "CycloneDX" or not isinstance(doc["components"], list):
        raise ValueError("Invalid inventory")
    stack = doc["components"].copy()
    index = defaultdict(set)
    while stack:
        item = stack.pop()
        key = (item["type"], item.get("group", ""), item["name"])
        version = item["version"]
        children = item.get("components", [])
        if not all(isinstance(s, str) for s in (*key, version)) or not all(
            (key[0], key[2], version)
        ):
            raise ValueError("Invalid component")
        if not isinstance(children, list):
            raise TypeError("Invalid children")
        index[key].add(version)
        stack.extend(children)
    return index


def analyze(path0: Path, path1: Path) -> dict[str, object]:
    old, new = inventory(path0), inventory(path1)
    changes = []
    for key in sorted(old.keys() | new.keys()):
        if old[key] != new[key]:
            changes.append(
                {
                    "component": key,
                    "added": sorted(new[key] - old[key]),
                    "removed": sorted(old[key] - new[key]),
                    "retained": sorted(old[key] & new[key]),
                }
            )
    return {"changes": changes}


def graph_index(path: Path) -> tuple:
    doc = json.loads(path.read_text(encoding="utf8"))
    root = doc.get("metadata", {}).get("component", {}).get("bom-ref")
    if root is not None and (not isinstance(root, str) or not root):
        raise ValueError("Invalid root")
    components = {}
    stack = doc["components"].copy()
    while stack:
        item = stack.pop()
        ref = item["bom-ref"]
        if not isinstance(ref, str) or not ref or ref in components or ref == root:
            raise ValueError("Invalid component reference")
        components[ref] = (
            item["type"],
            item.get("group", ""),
            item["name"],
            item["version"],
        )
        stack.extend(item.get("components", []))
    reverse = defaultdict(set)
    declared = set()
    deps = doc.get("dependencies", [])
    if not isinstance(deps, list):
        raise TypeError("Invalid dependencies")
    for edge in deps:
        source = edge["ref"]
        targets = edge.get("dependsOn", [])
        if not isinstance(source, str) or not source or not isinstance(targets, list):
            raise TypeError("Invalid edge")
        declared.add(source)
        for target in targets:
            if not isinstance(target, str) or not target:
                raise ValueError("Invalid reference")
            reverse[target].add(source)
            declared.add(target)
    return root, components, reverse, sorted(declared - components.keys() - {root})


def affected(index: tuple, other: dict) -> dict:
    from collections import deque

    root, nodes, parents, unknown = index
    existing = set(other.values())
    rows = []
    for ref, identity in sorted(nodes.items()):
        if identity in existing:
            continue
        queue = deque([ref])
        next_hop = {ref: None}
        while queue:
            child = queue.popleft()
            for parent in sorted(parents[child]):
                if parent not in next_hop:
                    next_hop[parent] = child
                    queue.append(parent)
        path = []
        current = root
        while current in next_hop:
            path.append(current)
            current = next_hop[current]
        rows.append(
            {
                "ref": ref,
                "identity": identity,
                "consumers": sorted(next_hop.keys() - {ref}),
                "root_path": path,
            }
        )
    return {"changes": rows, "unresolved": unknown}


def impact(before: Path, after: Path) -> dict:
    old, new = graph_index(before), graph_index(after)
    return {"removed": affected(old, new[1]), "added": affected(new, old[1])}


def evaluate_limits(report: dict, limits: list[str]) -> list[dict]:
    """Require every requested numeric ceiling to be satisfied."""
    import math

    checks = []
    for rule in limits:
        field, sep, raw = rule.partition("=")
        actual = report.get(field)
        if not sep or type(actual) not in (int, float):
            raise ValueError(
                "Input limit must reference a numeric field in the new analysis"
            )
        maximum = int(raw) if raw.lstrip("-").isdigit() else float(raw)
        if not math.isfinite(maximum) or not math.isfinite(actual):
            raise ValueError("Input limits must be finite")
        checks.append(
            {
                "field": field,
                "maximum": maximum,
                "actual": actual,
                "passed": actual <= maximum,
            }
        )
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path0", type=Path, metavar="BEFORE")
    parser.add_argument("path1", type=Path, metavar="AFTER")
    parser.add_argument(
        "--impact",
        action="store_true",
        help="Trace changed component versions back to their consumers through CycloneDX dependency graphs.",
    )
    parser.add_argument(
        "--routes",
        action="store_true",
        help="Find dependency bottlenecks and newly reachable components across two SBOMs.",
    )
    parser.add_argument(
        "--limit",
        action="append",
        default=[],
        metavar="FIELD=MAX",
        help="Fail with status 1 if a numeric routes metric exceeds its ceiling. Repeatable.",
    )
    parser.add_argument(
        "--html",
        type=Path,
        metavar="NEW_FILE.html",
        help="Save an offline report without overwriting an existing file",
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.4.0")
    args = parser.parse_args()
    if args.limit and not (args.routes):
        parser.error("--limit requires --routes")
    try:
        result = analyze(args.path0, args.path1)
        if args.impact:
            result["impact"] = impact(args.path0, args.path1)
        if args.routes:
            from bomstrata_analysis import routes

            report = routes(args.path0, args.path1)
            result["routes"] = report
            if args.limit:
                result["checks"] = evaluate_limits(report, args.limit)
        payload = json.dumps(result, indent=2, allow_nan=False)
        if args.html is not None:
            from report_view import export_report

            export_report(args.html, payload)
        print(payload)
        if any(not check["passed"] for check in result.get("checks", [])):
            raise SystemExit(1)
    except FileExistsError:
        parser.error("Report destination already exists. Choose a new .html filename.")
    except ValueError as exc:
        if type(exc) is ValueError and exc.args and str(exc).startswith("Input "):
            parser.error(str(exc))
        parser.error(
            "Invalid data or metric limit. Check input schema and FIELD=MAX values."
        )
    except (
        OSError,
        IndexError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        RecursionError,
    ) as exc:
        parser.error(
            f"Cannot process input ({type(exc).__name__}). Check input files and the format in README.md."
        )


if __name__ == "__main__":
    main()
