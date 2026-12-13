# Contributing to BOMStrata

## Development environment

Use a clean checkout with Python 3.11 or newer. No installation step is required. Keep the core executable offline and compatible with standard library Python.

## Code layout

- bomstrata.py owns argument parsing, baseline analysis and exit codes.
- bomstrata_analysis.py implements dependency routes.
- report_view.py and assets/report.html render a portable report.
- test_cli.py, test_advanced.py, test_workflow.py and test_report.py cover the public workflows.

## Before submitting

1. Create a small synthetic fixture demonstrating the behavior. Include an invalid or empty input where appropriate.
2. Run python -m unittest -v and the README quick start.
3. Compare JSON keys against example-report.json. Document behavior changes and preserve the default output whenever possible.
4. Run python bomstrata.py v1.json v2.json --routes --html preview.html and verify the sort, filter, JSON export and narrow layout if you changed the interface.
5. Check the diff for private paths, sensitive inputs and unrelated files. Update CHANGELOG.md and the reference when the public contract changes.

Describe your change, its motivation and the commands you ran. Use measured results for performance claims.
