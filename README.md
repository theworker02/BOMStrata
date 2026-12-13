<p align="center"><img src="assets/logo.svg" width="90" height="90" alt="BOMStrata logo"></p>
<h1 align="center">BOMStrata</h1>
<p align="center">Trace CycloneDX component changes, compare reachable dependencies and find components on every declared route.</p>
<p align="center"><a href="#quick-start">Quick start</a> · <a href="#reading-the-report">Report guide</a> · <a href="docs/reference.md">Reference</a> · <a href="CHANGELOG.md">Changes</a> · <a href="LICENSE">MIT license</a></p>

## About

A version diff tells you what changed. To decide where to review the change, BOMStrata also traces consumers, checks reachability and identifies dependencies through which every declared route to another component passes.

BOMStrata is a local Python tool from Magnexis. You can pipe results into another process, check a threshold in a build or send a colleague a self-contained HTML report. Analysis runs on your machine without a server, an account or third-party runtime packages.

![BOMStrata offline report showing dependency bottlenecks from the supplied fixture](assets/report.png)

## Quick start

Use Python 3.11 or newer on Windows, macOS or Linux. Download the [release source](https://github.com/theworker02/BOMStrata/releases/latest) and extract it, or clone the repository.

~~~sh
git clone https://github.com/theworker02/BOMStrata.git
cd BOMStrata
python bomstrata.py --version
~~~

From the repository root, run the small synthetic example first.

~~~sh
python bomstrata.py before.json after.json
~~~

To inspect the dependency routes results, run

~~~sh
python bomstrata.py v1.json v2.json --routes --limit largest_impact=1 --html review.html
~~~

Open the new file in your browser. The terminal still prints JSON. A report cannot replace an existing file, so choose a different filename for the next run. If your system uses python3 or py, substitute that executable for python.

## Reading the report

The application reaches codec only through parser. Parser therefore controls access to one downstream component, even though the version change is in codec.

The screenshot uses this same example. The table shows **dependency bottlenecks**. Use the column headings to sort, type in the filter to narrow the rows, or expand the JSON to inspect the complete analysis. Bars compare the absolute values in the second column. The numbers retain their signs. **Save JSON** always exports the full result. **Print report** uses the visible table.

Check unresolved references first. Missing edges can make a component look indispensable when another route exists in the real application.

## Input contract

Reads top-level and nested components. Identity uses type, group and name. Versions are opaque strings. This can combine packages from different registries. No vulnerability or license lookup.

See the [command reference](docs/reference.md) for assumptions, output fields, and the interpretation of edge cases. The [example JSON](example-report.json) is a complete result you can use to develop an integration.

## Choosing an analysis

### Dependency routes

This mode compares the declared dependency graphs using stable bom-ref identifiers. It computes which components dominate others. A dominator is present on every declared path from the application root to a downstream component. The ranking estimates which other components would become unreachable if a dependency disappeared. It does not predict runtime failure.

A root and unique references are required. Cycles are supported. Unknown references are listed and excluded from traversal. Edge changes are reported independently of version changes. With unstable references prefer --impact. The fixed-point algorithm stores sets per reachable node and is intended for modest graphs.

### Trace changed component versions back to their consumers through CycloneDX dependency graphs

~~~sh
python bomstrata.py v1.json v2.json --impact
~~~

The example upgrades a transitive codec. The report shows which consumers could be affected and a shortest declared path from the application to the codec for each snapshot. Reverse breadth-first traversal terminates even with cycles. The declared application is metadata.component.bom-ref. Without that root the report still lists consumers.

Components in this mode require unique bom-ref values. Unresolved dependency references are listed. Empty or incomplete dependencies can understate impact. Paths describe declared dependencies and do not prove runtime use.

The selectors can be combined in one invocation. The default mode reports an index of sections in HTML. Use the routes option to see the dedicated table shown above.

## Build checks

Use repeatable limits when a result should affect a build. Each check uses a numeric field in the routes object. Equality passes. Base your threshold on representative inputs. The value below intentionally fails against the bundled sample.

~~~sh
python bomstrata.py v1.json v2.json --routes --limit largest_impact=0
~~~

| Status | Meaning | Action |
| --- | --- | --- |
| 0 | Analysis completed and all supplied limits passed | Read the JSON before interpreting findings |
| 1 | A measured value exceeded a limit | Inspect the checks array and the report |
| 2 | A command, input or file operation was invalid | Read standard error and correct the invocation |

## Troubleshooting

- **The output file already exists.** Choose a fresh path with an .html suffix in a writable folder.
- **A field is missing.** Check the selector and compare your result with the example. The default command omits optional analyses.
- **The report opens without the interactive table.** Allow local scripts for this trusted file or use the JSON section. The report makes no network requests.
- **A fixture cannot be found.** Run the command from the extracted project directory. Keep the Python modules and assets folder together.

## Development

~~~sh
python -m unittest -v
python bomstrata.py --help
~~~

Start with [the contribution guide](CONTRIBUTING.md) for repository structure and validation steps. Read [security and data handling](SECURITY.md) before sharing inputs or reports.

## License

Released under the [MIT License](LICENSE) by Magnexis.
