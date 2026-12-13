# BOMStrata 0.4.0

Trace CycloneDX component changes, compare reachable dependencies and find components on every declared route.

## Highlights

- Find dependency bottlenecks and newly reachable components across two SBOMs.
- Save a portable offline report with --html. Filter and sort dependency bottlenecks, inspect the original JSON, or print the results.
- Use --limit to apply repeatable numeric ceilings with distinct exit codes for findings and invalid inputs.
- Updated documentation, tested examples and a dedicated project mark.

## Getting started

Download and extract the source archive. Run this command from its root with Python 3.11 or newer.

~~~sh
python bomstrata.py v1.json v2.json --routes --html review.html
~~~

The application reaches codec only through parser. Parser therefore controls access to one downstream component, even though the version change is in codec.

## Compatibility

Existing invocations retain JSON on standard output. Keep the entire source folder together. No third-party runtime packages are needed. Reports contain the full analysis and should be shared only with authorized readers.

Check unresolved references first. Missing edges can make a component look indispensable when another route exists in the real application.
