# BOMStrata reference

## Workflow

1. Run the baseline command to validate the inputs and establish a reference.
2. Enable the dedicated analysis and review its numeric fields.
3. Apply limits only after checking the units and missing-value conventions.
4. Archive the JSON with the tool version and input provenance. An HTML report retains its JSON, even when rows are filtered out.

| Purpose | Command |
| --- | --- |
| Baseline | python bomstrata.py before.json after.json |
| Alternative analysis | python bomstrata.py v1.json v2.json --impact |
| Dependency routes | python bomstrata.py v1.json v2.json --routes |

## Input boundaries

Reads top-level and nested components. Identity uses type, group and name. Versions are opaque strings. This can combine packages from different registries. No vulnerability or license lookup.

This mode compares the declared dependency graphs using stable bom-ref identifiers. It computes which components dominate others. A dominator is present on every declared path from the application root to a downstream component. The ranking estimates which other components would become unreachable if a dependency disappeared. It does not predict runtime failure.

A root and unique references are required. Cycles are supported. Unknown references are listed and excluded from traversal. Edge changes are reported independently of version changes. With unstable references prefer --impact. The fixed-point algorithm stores sets per reachable node and is intended for modest graphs.

## Report fields

The routes object drives the interactive view. The summary uses largest_impact, bottleneck_count, unresolved_count. The table displays ref, count, downstream. Search operates on displayed cells. Long lists may be easier to process directly from JSON.

The application reaches codec only through parser. Parser therefore controls access to one downstream component, even though the version change is in codec.

## Python usage

~~~python
from pathlib import Path
from bomstrata import analyze
from bomstrata_analysis import routes

baseline = analyze(Path("v1.json"), Path("v2.json"))
report = routes(Path("v1.json"), Path("v2.json"))
print(report["largest_impact"])
~~~

Use analyze before the optional function so the baseline input validation runs. Library calls raise exceptions instead of returning command exit codes.

## Interpreting results

Check unresolved references first. Missing edges can make a component look indispensable when another route exists in the real application.

The example upgrades a transitive codec. The report shows which consumers could be affected and a shortest declared path from the application to the codec for each snapshot. Reverse breadth-first traversal terminates even with cycles. The declared application is metadata.component.bom-ref. Without that root the report still lists consumers.

Components in this mode require unique bom-ref values. Unresolved dependency references are listed. Empty or incomplete dependencies can understate impact. Paths describe declared dependencies and do not prove runtime use.

## Report handling

Use --html with a new destination. The page embeds its logo and data and can be opened without this checkout. Numeric display values are rounded for readability. The embedded JSON preserves the original serialized precision. The report contains no remote dependencies.
