"""Report label statistics for annotation files.

Run from the project root:
    uv run python -m tasks.short_text.stats short-text.full.jsonl
    uv run python -m tasks.short_text.stats short-text.train.jsonl short-text.dev.jsonl short-text.test.jsonl
"""

import argparse
import re
from collections import Counter
from pathlib import Path

from taxonomy.encoding import map_labels

from .common import MAPPING_NAMES, ANNOTATIONS_DIR, TAXONOMY_PATH, load_mapping, read_jsonl
from data.short_text.annotation_inspect import check_labels, validate


def annotation_path(filename: str) -> Path:
    if not re.fullmatch(r"short-text\.[A-Za-z0-9_-]+\.jsonl", filename):
        raise ValueError(f"Expected an annotation filename, not a path: {filename}")
    matches = [
        path
        for path in (ANNOTATIONS_DIR / filename, ANNOTATIONS_DIR / "splits" / filename)
        if path.is_file()
    ]
    if not matches:
        raise FileNotFoundError(f"Annotation file not found under {ANNOTATIONS_DIR}: {filename}")
    if len(matches) > 1:
        raise ValueError(f"Ambiguous annotation filename under {ANNOTATIONS_DIR}: {filename}")
    return matches[0]


def read_annotations(filename: str, taxonomy: list[dict]) -> list[dict]:
    path = annotation_path(filename)
    rows = read_jsonl(path)
    if not rows:
        raise ValueError(f"No annotations in {path}")
    for row_number, row in enumerate(rows, 1):
        source = row.get("source") if isinstance(row, dict) else None
        dataset = source.get("dataset") if isinstance(source, dict) else None
        validate(row, dataset, f"{path}:{row_number}")
    check_labels(rows, taxonomy, path)
    return rows


def summarize(rows: list[dict], source_to_target: dict[str, str]) -> dict:
    mappable = [row for row in rows if set(row["labels"]).issubset(source_to_target)]
    counts = {
        "dataset": Counter(row["source"]["dataset"] for row in rows),
        "source_split": Counter(row.get("source_split", "(none)") for row in rows),
        "verified": Counter("true" if row["verified"] else "false" for row in rows),
        "labels_per_row": Counter(str(len(row["labels"])) for row in rows),
        "source_labels": Counter(label for row in rows for label in row["labels"]),
        "mapped_labels": Counter(
            label for row in mappable
            for label in map_labels(row["labels"], source_to_target)
        ),
    }
    return {"rows": len(rows), "mappable": len(mappable), "counts": counts}


def print_counts(
    title: str,
    key: str,
    reports: dict[str, dict],
    mapped: bool = False,
    values: list[str] | None = None,
) -> None:
    print(f"\n{title}")
    keys = list(reports.keys())
    header = ["value"] + keys
    print("  " + " | ".join(header))
    all_values = (
        values
        if values is not None
        else sorted({val for r in reports.values() for val in r["counts"][key]})
    )
    for val in all_values:
        row = [val]
        for name in keys:
            count = reports[name]["counts"][key][val]
            base = reports[name]["mappable"] if mapped else reports[name]["rows"]
            percent = f" ({count / base:.1%})" if base else ""
            row.append(f"{count}{percent}")
        print("  " + " | ".join(row))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", help="One or more annotation files under tasks/short_text/annotations/")
    parser.add_argument("--mapping", choices=MAPPING_NAMES, default="family")
    args = parser.parse_args()

    taxonomy = read_jsonl(TAXONOMY_PATH)
    mapping, source_to_target = load_mapping(args.mapping, taxonomy)
    reports = {
        filename: summarize(read_annotations(filename, taxonomy), source_to_target)
        for filename in args.files
    }

    print(f"Mapping: {args.mapping} ({len(mapping['target_labels'])} output classes)")
    total_rows = sum(r["rows"] for r in reports.values())
    print("Files:")
    for name, r in reports.items():
        percent = f" ({r['rows'] / total_rows:.1%} of input rows)" if len(reports) > 1 else ""
        excluded = r["rows"] - r["mappable"]
        print(f"  {name}: rows={r['rows']}{percent}; mappable={r['mappable']}, excluded={excluded}")

    print_counts("Datasets (% of file rows)", "dataset", reports)
    print_counts("Original source splits (% of file rows)", "source_split", reports)
    print_counts("Verification (% of file rows)", "verified", reports)
    print_counts("Labels per row (% of file rows)", "labels_per_row", reports)
    print_counts(
        "Source labels (% of file rows)",
        "source_labels",
        reports,
        values=[item["id"] for item in taxonomy],
    )
    print_counts(
        "Mapped labels (% of mappable rows)",
        "mapped_labels",
        reports,
        mapped=True,
        values=mapping["target_labels"],
    )


if __name__ == "__main__":
    main()
