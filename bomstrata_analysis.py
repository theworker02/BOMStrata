from collections import defaultdict, deque
from pathlib import Path

from bomstrata import graph_index


def dominators(root: str, children: dict, parents: dict) -> tuple:
    reachable = {root}
    todo = deque([root])
    order = []
    while todo:
        node = todo.popleft()
        for child in sorted(children.get(node, set())):
            if child not in reachable:
                reachable.add(child)
                order.append(child)
                todo.append(child)
    # Start with every possible dominator. Predecessor intersections only shrink.
    dom = {node: set(reachable) for node in order}
    dom[root] = {root}
    pending = deque(order)
    queued = set(order)
    while pending:
        node = pending.popleft()
        queued.remove(node)
        incoming = parents[node] & reachable
        common = set.intersection(*(dom[parent] for parent in incoming))
        new = common | {node}
        if new == dom[node]:
            continue
        dom[node] = new
        for child in sorted(children.get(node, set())):
            if child != root and child not in queued:
                pending.append(child)
                queued.add(child)
    return reachable, dom


def topology(path: Path) -> dict:
    root, nodes, parents, unresolved = graph_index(path)
    if not root:
        raise ValueError("Input needs metadata.component.bom-ref")
    valid = nodes.keys() | {root}
    children = defaultdict(set)
    edges = set()
    for target, sources in parents.items():
        if target not in valid:
            continue
        for source in sources & valid:
            children[source].add(target)
            edges.add((source, target))
    reachable, dom = dominators(root, children, parents)
    dependents = defaultdict(list)
    for target in sorted(reachable):
        for gate in dom[target] - {root, target}:
            dependents[gate].append(target)
    ranking = [
        {"ref": k, "count": len(v), "downstream": v} for k, v in dependents.items()
    ]
    ranking.sort(key=lambda r: (-r["count"], r["ref"]))
    return {
        "root": root,
        "reachable": sorted(reachable - {root}),
        "unreachable": sorted(nodes.keys() - reachable),
        "unresolved": unresolved,
        "bottlenecks": ranking,
        "edges": sorted(edges),
    }


def routes(before: Path, after: Path) -> dict:
    a, b = topology(before), topology(after)
    previous, current = set(a["reachable"]), set(b["reachable"])
    return {
        "before": a,
        "after": b,
        "newly_reachable": sorted(current - previous),
        "no_longer_reachable": sorted(previous - current),
        "added_edges": sorted(set(b["edges"]) - set(a["edges"])),
        "removed_edges": sorted(set(a["edges"]) - set(b["edges"])),
        "unresolved_count": len(b["unresolved"]),
        "bottleneck_count": len(b["bottlenecks"]),
        "largest_impact": max((r["count"] for r in b["bottlenecks"]), default=0),
    }
