from __future__ import annotations

import argparse
from pathlib import Path
import re

import pandas as pd


SENSORS = ["Haridwar", "Kannauj", "Kanpur", "Prayagraj", "Varanasi"]

DOWNSTREAM_KEYWORDS = {
    "ghazipur",
    "zamania",
    "ballia",
    "buxar",
    "patna",
    "bhagalpur",
    "begusarai",
    "mokama",
    "barauni",
    "chapra",
    "saran",
    "danapur",
    "fatuha",
    "munger",
    "kahalgaon",
}

HARIDWAR_KEYWORDS = {
    "dehradun",
    "haridwar",
    "rishikesh",
    "roorkee",
    "laksar",
    "iqbalpur",
    "mangalore",
    "manglore",
    "jhabrera",
}

KANPUR_KEYWORDS = {
    "kanpur",
    "unnao",
    "panki",
    "jajmau",
    "bithoor",
    "shuklaganj",
    "ghatampur",
    "chaubepur",
    "farrukhabad",
    "ghatiyaghat",
    "pandu",
}

PRAYAGRAJ_KEYWORDS = {
    "allahabad",
    "prayagraj",
    "naini",
    "phulpur",
    "fatehpur",
    "kaushambi",
    "sirsa",
    "rasoolabad",
    "sangam",
}

VARANASI_KEYWORDS = {
    "varanasi",
    "chandauli",
    "mirzapur",
    "vindhyachal",
    "chunar",
    "sonbhadra",
    "mau",
    "ghosi",
    "azamgarh",
    "tamsa",
    "raja talab",
    "manduadih",
    "ramnagar",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build sensor-specific upstream candidate industry sets for Phase 3 attribution."
    )
    parser.add_argument(
        "--input-file",
        type=Path,
        default=Path("phase3_data/industries_relevant_upstream.csv"),
        help="Filtered Phase 3 industry file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("phase3_sensor_candidates"),
        help="Directory where sensor-specific candidate files will be written.",
    )
    return parser.parse_args()


def normalize_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]+", " ", str(value).strip().lower()).strip()


def keyword_match(text: str, keywords: set[str]) -> bool:
    tokens = set(text.split())
    padded_text = f" {text} "
    for keyword in keywords:
        normalized_keyword = normalize_text(keyword)
        if not normalized_keyword:
            continue
        if " " in normalized_keyword:
            if f" {normalized_keyword} " in padded_text:
                return True
        elif normalized_keyword in tokens:
            return True
    return False


def affected_sensors_from_earliest(earliest_sensor: str) -> list[str]:
    start_index = SENSORS.index(earliest_sensor)
    return SENSORS[start_index:]


def classify_industry(row: pd.Series) -> tuple[str | None, str]:
    river = normalize_text(row.get("River", "")).replace(" ", "")
    text = " ".join(
        [
            normalize_text(row.get("State", "")),
            normalize_text(row.get("Name_Address", "")),
            normalize_text(row.get("Drain_or_Subtributary", "")),
        ]
    ).strip()

    if keyword_match(text, DOWNSTREAM_KEYWORDS):
        return None, "Downstream of Varanasi sensor chain"

    if river in {"ramganga", "kalieast"}:
        return "Kannauj", "Ramganga/Kali-East tributary assumed to enter before Kannauj"

    if river != "ganga":
        return None, "Outside current corridor river set"

    if keyword_match(text, HARIDWAR_KEYWORDS):
        return "Haridwar", "Upper Ganga / Uttarakhand main-stem source"

    if keyword_match(text, VARANASI_KEYWORDS):
        return "Varanasi", "Lower corridor source near Varanasi-Mirzapur-Tamsa reach"

    if keyword_match(text, PRAYAGRAJ_KEYWORDS):
        return "Prayagraj", "Mid-lower corridor source near Prayagraj-Fatehpur reach"

    if keyword_match(text, KANPUR_KEYWORDS):
        return "Kanpur", "Kanpur-Unnao corridor source"

    return "Kannauj", "Default upstream-middle corridor source"


def main() -> None:
    args = parse_args()
    industries = pd.read_csv(args.input_file)

    classified = industries.copy()
    classified[["earliest_sensor", "mapping_reason"]] = classified.apply(
        lambda row: pd.Series(classify_industry(row)),
        axis=1,
    )

    classified["affected_sensors"] = classified["earliest_sensor"].apply(
        lambda value: "|".join(affected_sensors_from_earliest(value)) if isinstance(value, str) else ""
    )

    candidate_master = classified[classified["earliest_sensor"].notna()].copy()
    removed_master = classified[classified["earliest_sensor"].isna()].copy()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    candidate_master.to_csv(args.output_dir / "industry_sensor_mapping_master.csv", index=False)
    removed_master.to_csv(args.output_dir / "industries_removed_after_sensor_mapping.csv", index=False)

    summary_rows = []
    for sensor in SENSORS:
        sensor_candidates = candidate_master[
            candidate_master["affected_sensors"].str.contains(sensor, regex=False)
        ].copy()
        sensor_file_name = sensor.lower().replace(" ", "_")
        sensor_candidates.to_csv(args.output_dir / f"{sensor_file_name}_candidates.csv", index=False)
        summary_rows.append({"sensor": sensor, "candidate_rows": len(sensor_candidates)})

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(args.output_dir / "sensor_candidate_summary.csv", index=False)

    earliest_counts = candidate_master["earliest_sensor"].value_counts().reindex(SENSORS, fill_value=0)

    print("Sensor-specific candidate sets created")
    print(f"- Input rows: {len(industries)}")
    print(f"- Candidate-mapped rows: {len(candidate_master)}")
    print(f"- Removed after sensor mapping: {len(removed_master)}")
    print("- Earliest affected sensor counts:")
    for sensor, count in earliest_counts.items():
        print(f"  - {sensor}: {count}")


if __name__ == "__main__":
    main()