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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path0", type=Path, metavar="BEFORE")
    parser.add_argument("path1", type=Path, metavar="AFTER")
    parser.add_argument(
        "--impact",
        action="store_true",
        help="Trace changed component versions back to their consumers through CycloneDX dependency graphs.",
    )
    args = parser.parse_args()
    try:
        result = analyze(args.path0, args.path1)
        if args.impact:
            result["impact"] = impact(args.path0, args.path1)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (
        OSError,
        IndexError,
        ValueError,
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
