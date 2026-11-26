# linkcheck

Check all links in Markdown files and report broken ones.

## Features

- Checks `[text](url)` links and bare URLs in `.md` files
- Concurrent checks with configurable timeout and parallelism
- CSV report output
- Exit code `1` if any link is broken (CI-friendly)

## Install

```bash
pip install .
```

## Usage

```bash
# Check a single file
linkcheck README.md

# Check a whole directory recursively
linkcheck docs

# Custom timeout and concurrency, write a CSV report
linkcheck docs --timeout 5 --concurrent 16 -o report.csv
```

## Exit codes

| Code | Meaning                       |
|------|-------------------------------|
| 0    | All links ok (or no links)    |
| 1    | At least one link is broken   |
| 2    | Usage / I/O error             |

## Testing

```bash
pip install pytest
pytest
```
