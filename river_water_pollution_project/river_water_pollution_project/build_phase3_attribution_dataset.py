from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


SENSOR_ORDER = ["Haridwar", "Kannauj", "Kanpur", "Prayagraj", "Varanasi"]

SECTOR_RISK_MULTIPLIER = {
    "tannery": 1.45,
    "distillery": 1.35,
    "sugar": 1.20,
    "pulp_paper": 1.20,
    "textile": 1.15,
    "chemical": 1.10,
    "food_beverage": 1.00,
    "power": 0.85,
    "other": 0.95,
}

SECTOR_MONTHLY_PROFILES = {
    "tannery": [1.05, 1.05, 1.02, 1.00, 0.98, 0.95, 0.88, 0.88, 0.92, 1.00, 1.06, 1.08],
    "distillery": [1.18, 1.18, 1.14, 1.10, 1.02, 0.95, 0.82, 0.80, 0.84, 0.92, 1.10, 1.18],
    "sugar": [1.25, 1.25, 1.18, 1.10, 0.92, 0.82, 0.65, 0.60, 0.68, 0.92, 1.18, 1.25],
    "pulp_paper": [1.02, 1.02, 1.02, 1.00, 0.98, 0.96, 0.92, 0.92, 0.95, 1.00, 1.02, 1.02],
    "textile": [0.98, 0.98, 1.00, 1.02, 1.05, 1.05, 0.96, 0.96, 1.10, 1.12, 1.12, 1.04],
    "chemical": [1.04, 1.04, 1.02, 1.02, 1.00, 0.98, 0.95, 0.95, 1.00, 1.04, 1.06, 1.06],
    "food_beverage": [1.00, 1.00, 1.00, 1.00, 1.02, 1.04, 0.98, 0.98, 1.00, 1.02, 1.02, 1.00],
    "power": [1.02, 1.02, 1.00, 0.98, 0.98, 1.00, 1.04, 1.04, 1.00, 0.98, 0.98, 1.00],
    "other": [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 0.96, 0.96, 0.98, 1.00, 1.00, 1.00],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a Phase 3 attribution dataset with monthly industry pressure features."
    )
    parser.add_argument(
        "--prepared-dir",
        type=Path,
        default=Path("prepared_data"),
        help="Directory containing model_dataset.csv and split CSVs.",
    )
    parser.add_argument(
        "--mapping-file",
        type=Path,
        default=Path("phase3_sensor_candidates/industry_sensor_mapping_master.csv"),
        help="Sensor-mapped industry master file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("phase3_attribution_data"),
        help="Directory where enriched datasets and pressure tables will be written.",
    )
    return parser.parse_args()


def normalize_sector(raw_value: object) -> str:
    text = str(raw_value).strip().lower() if pd.notna(raw_value) else ""

    if "tannery" in text:
        return "tannery"
    if "distill" in text:
        return "distillery"
    if "sugar" in text:
        return "sugar"
    if "pulp" in text or "paper" in text:
        return "pulp_paper"
    if "textile" in text or "dying" in text or "bleach" in text:
        return "textile"
    if "chemical" in text or "fertilizer" in text or "paint" in text or "pharm" in text or "polymer" in text:
        return "chemical"
    if "dairy" in text or "beverage" in text or "slaughter" in text or "food" in text:
        return "food_beverage"
    if "electricity" in text or "power" in text:
        return "power"
    return "other"


def compute_base_flow(row: pd.Series) -> float:
    wastewater = pd.to_numeric(row.get("Wastewater_Generation_m3_day"), errors="coerce")
    water_use = pd.to_numeric(row.get("Water_Consumption_m3_day"), errors="coerce")

    if pd.notna(wastewater) and wastewater > 0:
        return float(wastewater)
    if pd.notna(water_use) and water_use > 0:
        return float(water_use) * 0.7
    return 1.0


def month_profile(sector: str, month_number: int) -> float:
    profile = SECTOR_MONTHLY_PROFILES[sector]
    return float(profile[month_number - 1])


def build_industry_pressure_table(model_data: pd.DataFrame, mapping: pd.DataFrame) -> pd.DataFrame:
    sensor_to_index = {sensor: index for index, sensor in enumerate(SENSOR_ORDER)}
    timestamps = pd.Index(sorted(model_data["timestamp"].unique()))
    timestamp_lookup = set(timestamps)
    records: list[dict[str, object]] = []

    for row in mapping.itertuples(index=False):
        sector = row.sector
        earliest_sensor = row.earliest_sensor
        earliest_index = sensor_to_index[earliest_sensor]
        base_flow = float(row.base_flow)
        risk_multiplier = float(row.risk_multiplier)
        pressure_scale = np.log1p(base_flow) * risk_multiplier
        affected_sensors = [sensor.strip() for sensor in str(row.affected_sensors).split("|") if sensor.strip()]

        for sensor in affected_sensors:
            sensor_index = sensor_to_index[sensor]
            lag_steps = sensor_index - earliest_index
            transport_decay = 1.0 / (1.0 + 0.25 * lag_steps)

            for timestamp in timestamps:
                source_timestamp = timestamp - pd.DateOffset(months=lag_steps)
                if source_timestamp not in timestamp_lookup:
                    continue

                score = pressure_scale * month_profile(sector, source_timestamp.month) * transport_decay
                records.append(
                    {
                        "timestamp": timestamp,
                        "station": sensor,
                        "industry_id": int(row.SNo),
                        "industry_name": row.Name_Address,
                        "sector": sector,
                        "earliest_sensor": earliest_sensor,
                        "lag_steps": lag_steps,
                        "base_flow": base_flow,
                        "risk_multiplier": risk_multiplier,
                        "pressure_score": score,
                    }
                )

    return pd.DataFrame.from_records(records)


def main() -> None:
    args = parse_args()

    model_data = pd.read_csv(args.prepared_dir / "model_dataset.csv")
    model_data["timestamp"] = pd.to_datetime(model_data["timestamp"])
    model_data = model_data.sort_values(["station", "timestamp"]).reset_index(drop=True)
    model_data["record_id"] = np.arange(len(model_data))
    model_data["target_timestamp"] = model_data["timestamp"] + pd.offsets.MonthBegin(1)

    mapping = pd.read_csv(args.mapping_file)
    mapping = mapping.copy()
    mapping["sector"] = mapping["Type_of_Industry"].apply(normalize_sector)
    mapping["base_flow"] = mapping.apply(compute_base_flow, axis=1)
    mapping["risk_multiplier"] = mapping["sector"].map(SECTOR_RISK_MULTIPLIER)

    pressure_long = build_industry_pressure_table(model_data, mapping)
    pressure_wide = (
        pressure_long.groupby(["timestamp", "station", "sector"], as_index=False)["pressure_score"]
        .sum()
        .pivot(index=["timestamp", "station"], columns="sector", values="pressure_score")
        .fillna(0.0)
        .reset_index()
    )
    pressure_wide.columns = [
        column if isinstance(column, str) else column
        for column in pressure_wide.columns
    ]
    sector_columns = [column for column in pressure_wide.columns if column not in {"timestamp", "station"}]
    rename_map = {column: f"industry_pressure_{column}" for column in sector_columns}
    pressure_wide = pressure_wide.rename(columns=rename_map)
    pressure_wide["industry_pressure_total"] = pressure_wide[list(rename_map.values())].sum(axis=1)

    zone_pressure = (
        pressure_long.groupby(["timestamp", "station", "earliest_sensor"], as_index=False)["pressure_score"]
        .sum()
        .pivot(index=["timestamp", "station"], columns="earliest_sensor", values="pressure_score")
        .fillna(0.0)
        .reset_index()
    )
    zone_columns = [column for column in zone_pressure.columns if column not in {"timestamp", "station"}]
    zone_pressure = zone_pressure.rename(
        columns={column: f"upstream_zone_pressure_{str(column).lower()}" for column in zone_columns}
    )

    enriched = model_data.merge(pressure_wide, on=["timestamp", "station"], how="left")
    enriched = enriched.merge(zone_pressure, on=["timestamp", "station"], how="left")

    pressure_feature_columns = [column for column in enriched.columns if column.startswith("industry_pressure_") or column.startswith("upstream_zone_pressure_")]
    enriched[pressure_feature_columns] = enriched[pressure_feature_columns].fillna(0.0)

    train_df = enriched[enriched["year"] <= 2021].copy()
    val_df = enriched[enriched["year"] == 2022].copy()
    test_df = enriched[enriched["year"] >= 2023].copy()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    mapping.to_csv(args.output_dir / "industry_mapping_with_sectors.csv", index=False)
    pressure_long.to_csv(args.output_dir / "industry_monthly_pressure_long.csv", index=False)
    pressure_wide.to_csv(args.output_dir / "sensor_sector_monthly_pressure.csv", index=False)
    enriched.to_csv(args.output_dir / "phase3_model_dataset.csv", index=False)
    train_df.to_csv(args.output_dir / "train.csv", index=False)
    val_df.to_csv(args.output_dir / "validation.csv", index=False)
    test_df.to_csv(args.output_dir / "test.csv", index=False)

    sector_summary = (
        mapping.groupby("sector", as_index=False)
        .agg(industry_rows=("SNo", "count"), total_base_flow=("base_flow", "sum"))
        .sort_values("total_base_flow", ascending=False)
    )
    sector_summary.to_csv(args.output_dir / "sector_summary.csv", index=False)

    print("Wrote files:")
    print(f"- {args.output_dir / 'industry_mapping_with_sectors.csv'}")
    print(f"- {args.output_dir / 'industry_monthly_pressure_long.csv'}")
    print(f"- {args.output_dir / 'sensor_sector_monthly_pressure.csv'}")
    print(f"- {args.output_dir / 'phase3_model_dataset.csv'}")
    print(f"- {args.output_dir / 'train.csv'}")
    print(f"- {args.output_dir / 'validation.csv'}")
    print(f"- {args.output_dir / 'test.csv'}")
    print(f"- {args.output_dir / 'sector_summary.csv'}")
    print()
    print(f"Rows in enriched dataset: {len(enriched)}")
    print(f"Industry-month-sensor pressure rows: {len(pressure_long)}")
    print(f"Pressure feature columns added: {len(pressure_feature_columns)}")


if __name__ == "__main__":
    main()