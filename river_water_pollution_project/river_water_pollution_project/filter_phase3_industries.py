from __future__ import annotations

import argparse
from pathlib import Path
import re

import pandas as pd


RELEVANT_RIVERS = {"ganga", "ramganga", "kalieast"}
DOWNSTREAM_STATES = {"bihar", "westbengal"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filter industries that are downstream of the Haridwar-Varanasi sensor corridor."
    )
    parser.add_argument(
        "--input-file",
        type=Path,
        default=Path("grossly_polluting_industries_764.csv"),
        help="Path to the raw grossly polluting industries CSV.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("phase3_data"),
        help="Directory where the filtered Phase 3 files will be written.",
    )
    return parser.parse_args()


def normalize_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def main() -> None:
    args = parse_args()
    industries = pd.read_csv(args.input_file)

    working = industries.copy()
    working["river_normalized"] = working["River"].map(normalize_text)
    working["state_normalized"] = working["State"].map(normalize_text)

    relevant_river_mask = working["river_normalized"].isin(RELEVANT_RIVERS)
    downstream_state_mask = working["state_normalized"].isin(DOWNSTREAM_STATES)

    relevant = working[relevant_river_mask & ~downstream_state_mask].copy()
    removed = working[relevant_river_mask & downstream_state_mask].copy()
    other_river_rows = working[~relevant_river_mask].copy()

    removed["removal_reason"] = "Downstream of Varanasi sensor corridor"
    if not other_river_rows.empty:
        other_river_rows["removal_reason"] = "Outside current corridor river set"

    args.output_dir.mkdir(parents=True, exist_ok=True)

    relevant.drop(columns=["river_normalized", "state_normalized"]).to_csv(
        args.output_dir / "industries_relevant_upstream.csv",
        index=False,
    )
    removed.drop(columns=["river_normalized", "state_normalized"]).to_csv(
        args.output_dir / "industries_removed_downstream.csv",
        index=False,
    )
    if not other_river_rows.empty:
        other_river_rows.drop(columns=["river_normalized", "state_normalized"]).to_csv(
            args.output_dir / "industries_removed_other_rivers.csv",
            index=False,
        )

    summary = pd.DataFrame(
        [
            {"category": "raw_input", "rows": len(industries)},
            {"category": "relevant_upstream", "rows": len(relevant)},
            {"category": "removed_downstream", "rows": len(removed)},
            {"category": "removed_other_rivers", "rows": len(other_river_rows)},
        ]
    )
    summary.to_csv(args.output_dir / "industry_filter_summary.csv", index=False)

    print("Phase 3 industry filter complete")
    print(f"- Raw rows: {len(industries)}")
    print(f"- Relevant upstream rows: {len(relevant)}")
    print(f"- Removed downstream rows: {len(removed)}")
    print(f"- Removed other river rows: {len(other_river_rows)}")


if __name__ == "__main__":
    main()