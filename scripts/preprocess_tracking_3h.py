#!/usr/bin/env python3

import csv
import subprocess
from datetime import datetime
from pathlib import Path


INPUT_PATH = Path("data/raw/LifeTrack White Stork SW Germany_2016-2023-gps.csv")
OUTPUT_PATH = Path("data/processed/cleaned_tracking_3h.csv")
TEMP_DIR = Path("data/processed/.tmp")
FILTERED_TSV = TEMP_DIR / "filtered_tracking.tsv"
SORTED_TSV = TEMP_DIR / "sorted_tracking.tsv"

KEEP_COLUMNS = [
    "individual-local-identifier",
    "timestamp",
    "location-lat",
    "location-long",
    "algorithm-marked-outlier",
    "import-marked-outlier",
    "manually-marked-outlier",
]

DOWNSAMPLE_SECONDS = 3 * 60 * 60


def parse_timestamp(value):
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def parse_float(value):
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def is_marked_outlier(value):
    if value is None:
        return False
    normalized = value.strip().lower()
    if not normalized:
        return False
    return normalized in {"true", "t", "1", "yes", "y"}


def filter_raw_rows():
    rows_before_cleaning = 0
    rows_after_missing_invalid = 0
    rows_after_outlier_filtering = 0

    with INPUT_PATH.open("r", encoding="utf-8", newline="") as input_handle, FILTERED_TSV.open(
        "w", encoding="utf-8", newline=""
    ) as filtered_handle:
        reader = csv.DictReader(input_handle)
        missing_columns = [column for column in KEEP_COLUMNS if column not in (reader.fieldnames or [])]
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")

        writer = csv.writer(filtered_handle, delimiter="\t")

        for row in reader:
            rows_before_cleaning += 1

            bird_id = row["individual-local-identifier"].strip()
            timestamp_raw = row["timestamp"].strip()
            lat_raw = row["location-lat"].strip()
            lon_raw = row["location-long"].strip()

            timestamp_dt = parse_timestamp(timestamp_raw)
            lat_value = parse_float(lat_raw)
            lon_value = parse_float(lon_raw)

            if timestamp_dt is None or lat_value is None or lon_value is None:
                continue
            if lat_value == 0.0 and lon_value == 0.0:
                continue

            rows_after_missing_invalid += 1

            algorithm_outlier = row.get("algorithm-marked-outlier", "")
            import_outlier = row.get("import-marked-outlier", "")
            manual_outlier = row.get("manually-marked-outlier", "")
            if (
                is_marked_outlier(algorithm_outlier)
                or is_marked_outlier(import_outlier)
                or is_marked_outlier(manual_outlier)
            ):
                continue

            rows_after_outlier_filtering += 1

            writer.writerow(
                [
                    bird_id,
                    timestamp_dt.isoformat(sep=" "),
                    f"{lat_value:.7f}",
                    f"{lon_value:.7f}",
                    algorithm_outlier.strip(),
                    import_outlier.strip(),
                    manual_outlier.strip(),
                ]
            )

    return rows_before_cleaning, rows_after_missing_invalid, rows_after_outlier_filtering


def sort_filtered_rows():
    subprocess.run(
        [
            "sort",
            "-t",
            "\t",
            "-k1,1",
            "-k2,2",
            "-k3,3",
            "-k4,4",
            str(FILTERED_TSV),
            "-o",
            str(SORTED_TSV),
        ],
        check=True,
    )


def deduplicate_and_downsample():
    rows_after_deduplication = 0
    rows_after_downsampling = 0

    unique_birds = set()
    min_timestamp = None
    max_timestamp = None
    min_lat = None
    max_lat = None
    min_lon = None
    max_lon = None

    previous_exact_key = None
    current_bird = None
    last_kept_timestamp = None

    with SORTED_TSV.open("r", encoding="utf-8", newline="") as sorted_handle, OUTPUT_PATH.open(
        "w", encoding="utf-8", newline=""
    ) as output_handle:
        reader = csv.reader(sorted_handle, delimiter="\t")
        writer = csv.writer(output_handle)
        writer.writerow(KEEP_COLUMNS)

        for row in reader:
            bird_id, timestamp_raw, lat_raw, lon_raw, algorithm_outlier, import_outlier, manual_outlier = row
            exact_key = (bird_id, timestamp_raw, lat_raw, lon_raw)
            if exact_key == previous_exact_key:
                continue

            previous_exact_key = exact_key
            rows_after_deduplication += 1

            timestamp_dt = parse_timestamp(timestamp_raw)
            lat_value = float(lat_raw)
            lon_value = float(lon_raw)

            if bird_id != current_bird:
                current_bird = bird_id
                last_kept_timestamp = None

            if last_kept_timestamp is not None:
                elapsed_seconds = (timestamp_dt - last_kept_timestamp).total_seconds()
                if elapsed_seconds < DOWNSAMPLE_SECONDS:
                    continue

            last_kept_timestamp = timestamp_dt
            rows_after_downsampling += 1
            unique_birds.add(bird_id)

            min_timestamp = timestamp_raw if min_timestamp is None else min(min_timestamp, timestamp_raw)
            max_timestamp = timestamp_raw if max_timestamp is None else max(max_timestamp, timestamp_raw)
            min_lat = lat_value if min_lat is None else min(min_lat, lat_value)
            max_lat = lat_value if max_lat is None else max(max_lat, lat_value)
            min_lon = lon_value if min_lon is None else min(min_lon, lon_value)
            max_lon = lon_value if max_lon is None else max(max_lon, lon_value)

            writer.writerow(
                [
                    bird_id,
                    timestamp_raw,
                    lat_raw,
                    lon_raw,
                    algorithm_outlier,
                    import_outlier,
                    manual_outlier,
                ]
            )

    return {
        "rows_after_deduplication": rows_after_deduplication,
        "rows_after_downsampling": rows_after_downsampling,
        "unique_birds_remaining": len(unique_birds),
        "min_timestamp": min_timestamp,
        "max_timestamp": max_timestamp,
        "min_lat": min_lat,
        "max_lat": max_lat,
        "min_lon": min_lon,
        "max_lon": max_lon,
    }


def cleanup_temp_files():
    for path in [FILTERED_TSV, SORTED_TSV]:
        if path.exists():
            path.unlink()


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    rows_before_cleaning, rows_after_missing_invalid, rows_after_outlier_filtering = filter_raw_rows()
    sort_filtered_rows()
    summary = deduplicate_and_downsample()
    cleanup_temp_files()

    print("Preprocessing summary:")
    print(f"- rows before cleaning: {rows_before_cleaning}")
    print(f"- rows after removing missing/invalid coordinates: {rows_after_missing_invalid}")
    print(f"- rows after outlier filtering: {rows_after_outlier_filtering}")
    print(f"- rows after deduplication: {summary['rows_after_deduplication']}")
    print(f"- rows after downsampling: {summary['rows_after_downsampling']}")
    print(f"- number of unique birds remaining: {summary['unique_birds_remaining']}")
    print(f"- new timestamp range: {summary['min_timestamp']} to {summary['max_timestamp']}")
    print(f"- min latitude: {summary['min_lat']}")
    print(f"- max latitude: {summary['max_lat']}")
    print(f"- min longitude: {summary['min_lon']}")
    print(f"- max longitude: {summary['max_lon']}")
    print(f"- saved cleaned file: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
