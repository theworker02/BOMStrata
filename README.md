# BOMStrata

**Trace changed component versions back to their consumers through CycloneDX dependency graphs.**

## Try the advanced analysis

~~~sh
python bomstrata.py v1.json v2.json --impact
~~~

The example upgrades a transitive codec. The report shows which consumers could be affected and a shortest declared path from the application to the codec for each snapshot. Reverse breadth-first traversal terminates even with cycles. The declared application is metadata.component.bom-ref. Without that root the report still lists consumers.

Components in this mode require unique bom-ref values. Unresolved dependency references are listed. Empty or incomplete dependencies can understate impact. Paths describe declared dependencies and do not prove runtime use.

The extra report appears under "impact". Omit --impact for the original JSON shape. For Python callers, call analyze first to validate the inputs, then call impact with the same paths.

<details>
<summary>Example output for the impact field</summary>

~~~json
{
  "removed": {
    "changes": [
      {
        "ref": "codec",
        "identity": [
          "library",
          "",
          "codec",
          "1"
        ],
        "consumers": [
          "app",
          "parser"
        ],
        "root_path": [
          "app",
          "parser",
          "codec"
        ]
      }
    ],
    "unresolved": []
  },
  "added": {
    "changes": [
      {
        "ref": "codec",
        "identity": [
          "library",
          "",
          "codec",
          "2"
        ],
        "consumers": [
          "app",
          "parser"
        ],
        "root_path": [
          "app",
          "parser",
          "codec"
        ]
      }
    ],
    "unresolved": []
  }
}
~~~

</details>

## Basic usage

From this directory on Windows, macOS or Linux with Python 3.11+.

```sh
python bomstrata.py before.json after.json
python -m unittest -v
```

## Baseline input and interpretation

Reads top-level and nested components. Identity uses type, group and name. Versions are opaque strings. This can combine packages from different registries. No vulnerability or license lookup.

## Integration

Import `analyze` from `bomstrata` and pass pathlib.Path objects in the same order as the CLI. The CLI writes JSON to stdout and exits 0 on analysis, including findings. Invalid input exits 2. Use the JSON fields to set your own automation policy.

## Scope

Version 0.2.0. Uses only the Python standard library. Use trusted, bounded files and treat reports as potentially sensitive. Examples are synthetic. No network access or telemetry.

MIT © 2026 Magnexis
