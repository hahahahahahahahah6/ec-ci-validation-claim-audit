# Ecuadorian identity number claim audit

This tool compares selected documentation statements with static Python call evidence. It does not run the inspected project or establish whether an identity belongs to a real person. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m ec_ci_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to the supported library and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks an Ecuadorian number. Review findings manually.

Finding identifiers:

```text
documented-ec-ci-validation-claim-false
documented-no-ec-ci-validation-claim-false
```

`--ignore` suppresses comma-separated identifiers and may be repeated. `--fail-on` takes comma-separated identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

For upstream version 2.2, the canonical input has ten digits. Checks run in length, format, component, then checksum order. Province prefixes are 01 through 24, 30, or 50, and the third digit is at most 6. The checksum alternates weights 2 and 1, subtracting 9 from products over 9; the sum must be divisible by 10. Compact removes spaces and hyphens and uppercases the result. The module exposes `validate`, `is_valid`, `compact`, and `clean`, but no `format` or `calc_check_digit`. This scanner does not reimplement it.

Run tests with `python3 -m unittest discover -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
