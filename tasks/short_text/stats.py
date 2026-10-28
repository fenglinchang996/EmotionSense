"""Report label and scope statistics for annotation files.

Run from the project root:
    uv run python -m tasks.short_text.stats short-text.full.jsonl
    uv run python -m tasks.short_text.stats short-text.train.jsonl short-text.dev.jsonl short-text.test.jsonl
"""

import argparse
import re
from collections import Counter
from pathlib import Path

from taxonomy.encoding import map_labels

from .inspect import TAXONOMY, check_labels, load_mapping, read_jsonl
from .merge import ANNOTATIONS_DIR, validate

SCOPE_AXES = ("formats", "genres", "topics")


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
    for axis in SCOPE_AXES:
        values = Counter(value for row in rows for value in set(row["scope"][axis]))
        values["(empty)"] = sum(not row["scope"][axis] for row in rows)
        counts[f"scope.{axis}"] = values
        counts[f"scope.{axis}.classified_by"] = Counter(
            row["scope"]["classified_by"][axis] or "(none)" for row in rows
        )
    return {"rows": len(rows), "mappable": len(mappable), "counts": counts}


def print_counts(
    title: str,
    key: str,
    reports: dict[str, dict],
    *,
    mapped: bool = False,
    values: list[str] | None = None,
) -> None:
    filenames = list(reports)
    counters = [reports[name]["counts"][key] for name in filenames]
    labels = values if values is not None else sorted(set().union(*(set(c) for c in counters)))
    print(f"\n{title}")
    print("  value | " + " | ".join(filenames))
    for label in labels:
        cells = []
        for filename, counter in zip(filenames, counters, strict=True):
            denominator = reports[filename]["mappable" if mapped else "rows"]
            count = counter[label]
            cells.append(
                f"{count} ({count / denominator:.1%})" if denominator else f"{count} (-)"
            )
        print(f"  {label} | " + " | ".join(cells))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "filenames", nargs="+", help="Names of JSONL files in annotations/ or annotations/splits/"
    )
    parser.add_argument("--mapping", choices=("family", "go"), default="family")
    args = parser.parse_args()
    if len(args.filenames) != len(set(args.filenames)):
        parser.error("Each filename may be given only once")

    taxonomy = read_jsonl(TAXONOMY)
    mapping, source_to_target = load_mapping(args.mapping, taxonomy)
    reports = {
        filename: summarize(read_annotations(filename, taxonomy), source_to_target)
        for filename in args.filenames
    }

    print(f"Mapping: {args.mapping} ({len(mapping['target_labels'])} output classes)")
    print("Files:")
    total = sum(report["rows"] for report in reports.values())
    show_share = len(reports) > 1
    for filename, report in reports.items():
        rows = report["rows"]
        share = f" ({rows / total:.1%} of input rows)" if show_share else ""
        print(
            f"  {filename}: rows={rows}{share}; "
            f"mappable={report['mappable']}, excluded={rows - report['mappable']}"
        )

    for title, key in (
        ("Datasets (% of file rows)", "dataset"),
        ("Original source splits (% of file rows)", "source_split"),
        ("Verification (% of file rows)", "verified"),
        ("Labels per row (% of file rows)", "labels_per_row"),
        ("Source labels (% of file rows)", "source_labels"),
    ):
        print_counts(title, key, reports)
    print_counts(
        "Mapped labels (% of mappable rows)",
        "mapped_labels",
        reports,
        mapped=True,
        values=mapping["target_labels"],
    )
    for axis in SCOPE_AXES:
        print_counts(f"Scope {axis} (% of file rows)", f"scope.{axis}", reports)
        print_counts(
            f"Scope {axis} classified by (% of file rows)",
            f"scope.{axis}.classified_by",
            reports,
        )


if __name__ == "__main__":
    main()
