#!/usr/bin/env python3
"""Count preclassified, anonymized user-message patterns; do not access history."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

FIELDS = {"role", "case_id", "pattern_id", "kind"}
LIMITS = {"correction": 2, "manual-work": 3, "question": 2, "boundary": 2}
OPAQUE = re.compile(r"[a-zA-Z0-9_-]{1,64}\Z")

def unique_fields(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate field")
    return record

def summarize(lines):
    groups = defaultdict(set)
    kinds_by_pattern = {}
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=unique_fields)
            if not isinstance(row, dict) or set(row) != FIELDS:
                raise ValueError("expected only the four anonymized fields")
            if row["role"] != "user":
                continue
            case, pattern, kind = (row[k] for k in ("case_id", "pattern_id", "kind"))
            if not all(isinstance(v, str) and OPAQUE.fullmatch(v) for v in (case, pattern)):
                raise ValueError("case_id and pattern_id must be opaque tokens")
            if not isinstance(kind, str) or kind not in LIMITS:
                raise ValueError("invalid kind")
            if kinds_by_pattern.setdefault(pattern, kind) != kind:
                raise ValueError("conflicting kinds for a pattern")
            groups[(pattern, kind)].add(case)
        except (ValueError, TypeError, KeyError) as exc:
            # No raw record content in diagnostics.
            raise ValueError(f"Invalid anonymized record at line {number}") from None
    return [
        {"pattern_id": pattern, "kind": kind, "distinct_cases": len(cases),
         "candidate": len(cases) >= LIMITS[kind],
         "boundary_review_only": kind == "boundary"}
        for (pattern, kind), cases in sorted(groups.items())
    ]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="explicitly authorized anonymized JSONL")
    args = parser.parse_args()
    try:
        with args.records.open(encoding="utf-8") as lines:
            result = summarize(lines)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc if isinstance(exc, ValueError) else 'Unable to read the selected input file'}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
