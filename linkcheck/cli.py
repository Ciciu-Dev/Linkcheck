"""Command-line interface for linkcheck."""

import argparse
import csv
import sys
from pathlib import Path

from linkcheck.checker import check_file, LinkResult

EXIT_OK = 0
EXIT_BROKEN = 1
EXIT_ERROR = 2


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="linkcheck",
        description="Check all links in Markdown files and report broken ones.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        help="A Markdown file, or a directory to search recursively",
    )
    parser.add_argument(
        "-t", "--timeout",
        type=float,
        default=10.0,
        help="Per-request timeout in seconds (default: 10)",
    )
    parser.add_argument(
        "-c", "--concurrent",
        type=int,
        default=8,
        help="Number of links checked in parallel (default: 8)",
    )
    parser.add_argument(
        "-o", "--output",
        help="Write a CSV report to this file",
    )
    return parser.parse_args(argv)


def find_markdown_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return sorted(path.rglob("*.md"))


def print_report(results: list[LinkResult]) -> None:
    for r in results:
        line = r.url
        if r.line > 0:
            line += f"  (line {r.line})"
        print(f"[{r.status.upper():7s}] {line}  {r.detail}")


def write_csv(results: list[LinkResult], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "line", "status", "detail"])
        for r in results:
            writer.writerow([r.url, r.line, r.status, r.detail])


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    path = Path(args.path) if args.path else Path(".")
    if not path.exists():
        print(f"error: {path} does not exist", file=sys.stderr)
        return EXIT_ERROR

    files = find_markdown_files(path)
    if not files:
        print("no markdown files found", file=sys.stderr)
        return EXIT_OK

    all_results: list[LinkResult] = []
    for file in files:
        try:
            all_results.extend(check_file(file, args.timeout, args.concurrent))
        except Exception as exc:
            print(f"error: could not read {file}: {exc}", file=sys.stderr)
            return EXIT_ERROR

    if not all_results:
        print("no links found")
        return EXIT_OK

    print_report(all_results)
    broken = [r for r in all_results if r.status != "ok"]
    print(f"\n{len(all_results) - len(broken)} ok, {len(broken)} problems")

    if args.output:
        write_csv(all_results, Path(args.output))
        print(f"CSV report written to {args.output}")

    return EXIT_BROKEN if broken else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
