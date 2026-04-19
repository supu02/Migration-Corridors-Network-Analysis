#!/usr/bin/env python3

import csv
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


DATA_PATH = Path("data/raw/LifeTrack White Stork SW Germany_2016-2023-gps.csv")
FIGURES_DIR = Path("figures")
HISTOGRAM_PATH = FIGURES_DIR / "records_per_bird_histogram.png"
SCATTER_PATH = FIGURES_DIR / "all_gps_points_scatter.png"
SCATTER_BATCH_SIZE = 200_000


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


def has_text(value):
    return value is not None and value.strip() != ""


def flush_scatter(ax, longitudes, latitudes):
    if not longitudes:
        return
    ax.scatter(
        longitudes,
        latitudes,
        s=0.05,
        alpha=0.10,
        color="#1f77b4",
        linewidths=0,
        rasterized=True,
    )
    longitudes.clear()
    latitudes.clear()


def summarize_missing(missing_counts, total_rows):
    worst_rate = max(missing_counts.values()) / total_rows if total_rows else 0.0
    if worst_rate == 0:
        return "No missing values in the key fields we checked."
    if worst_rate < 0.01:
        return "Missingness in the key fields is very low."
    if worst_rate < 0.10:
        return "There are some missing values in key fields, but not at a worrying level."
    return "At least one key field has substantial missingness and will need filtering."


def summarize_dominance(top_counts, total_rows):
    if not top_counts or total_rows == 0:
        return "Could not assess bird-level concentration."
    top_bird, top_count = top_counts[0]
    top_share = top_count / total_rows
    top_10_share = sum(count for _, count in top_counts[:10]) / total_rows
    if top_share > 0.20:
        return (
            f"Some birds clearly dominate the dataset: the top bird ({top_bird}) makes up "
            f"{top_share:.1%} of all records, and the top 10 birds make up {top_10_share:.1%}."
        )
    if top_share > 0.05:
        return (
            f"There is some concentration: the top bird ({top_bird}) makes up "
            f"{top_share:.1%} of all records, and the top 10 birds make up {top_10_share:.1%}."
        )
    return (
        f"Records are not dominated by a single bird: the top bird ({top_bird}) makes up "
        f"{top_share:.1%} of all records, and the top 10 birds make up {top_10_share:.1%}."
    )


def summarize_geography(min_lat, max_lat, min_lon, max_lon, broad_outlier_count, zero_coord_count):
    range_text = (
        f"Latitude spans from {min_lat:.4f} to {max_lat:.4f} and longitude spans from "
        f"{min_lon:.4f} to {max_lon:.4f}."
    )
    if broad_outlier_count == 0 and zero_coord_count == 0:
        return (
            f"The geographic range looks reasonable for large-scale white stork movement. {range_text} "
            "There are no obvious broad-range coordinate issues."
        )
    return (
        f"The geographic range is broadly plausible, but there are {broad_outlier_count} points outside "
        f"a wide Europe-Africa bounding box and {zero_coord_count} exact 0,0 coordinates. {range_text}"
    )


def summarize_outliers(broad_outlier_count, zero_coord_count):
    if broad_outlier_count == 0 and zero_coord_count == 0:
        return "No obvious coordinate outliers showed up in a broad sanity check."
    return (
        f"There may be a few obvious outliers: {broad_outlier_count} points fall outside a broad "
        f"bounding box and {zero_coord_count} points are exactly at 0,0."
    )


def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    total_rows = 0
    min_timestamp = None
    max_timestamp = None
    min_lat = None
    max_lat = None
    min_lon = None
    max_lon = None
    broad_outlier_count = 0
    zero_coord_count = 0
    missing_counts = {
        "timestamp": 0,
        "location-lat": 0,
        "location-long": 0,
        "individual-local-identifier": 0,
    }
    bird_counts = Counter()
    example_rows = []

    scatter_fig, scatter_ax = plt.subplots(figsize=(12, 7), dpi=200)
    scatter_lons = []
    scatter_lats = []

    with DATA_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []

        for row in reader:
            total_rows += 1

            if len(example_rows) < 10:
                example_rows.append(row)

            timestamp = row.get("timestamp", "")
            latitude = row.get("location-lat", "")
            longitude = row.get("location-long", "")
            bird_id = row.get("individual-local-identifier", "")

            if not has_text(timestamp):
                missing_counts["timestamp"] += 1
            else:
                if min_timestamp is None or timestamp < min_timestamp:
                    min_timestamp = timestamp
                if max_timestamp is None or timestamp > max_timestamp:
                    max_timestamp = timestamp

            if not has_text(latitude):
                missing_counts["location-lat"] += 1
            if not has_text(longitude):
                missing_counts["location-long"] += 1
            if not has_text(bird_id):
                missing_counts["individual-local-identifier"] += 1
            else:
                bird_counts[bird_id] += 1

            lat_value = parse_float(latitude)
            lon_value = parse_float(longitude)

            if lat_value is not None:
                min_lat = lat_value if min_lat is None else min(min_lat, lat_value)
                max_lat = lat_value if max_lat is None else max(max_lat, lat_value)

            if lon_value is not None:
                min_lon = lon_value if min_lon is None else min(min_lon, lon_value)
                max_lon = lon_value if max_lon is None else max(max_lon, lon_value)

            if lat_value is not None and lon_value is not None:
                if lat_value == 0.0 and lon_value == 0.0:
                    zero_coord_count += 1
                if lat_value < -40 or lat_value > 70 or lon_value < -30 or lon_value > 60:
                    broad_outlier_count += 1

                scatter_lons.append(lon_value)
                scatter_lats.append(lat_value)
                if len(scatter_lons) >= SCATTER_BATCH_SIZE:
                    flush_scatter(scatter_ax, scatter_lons, scatter_lats)

    flush_scatter(scatter_ax, scatter_lons, scatter_lats)

    scatter_ax.set_title("All GPS Points")
    scatter_ax.set_xlabel("Longitude")
    scatter_ax.set_ylabel("Latitude")
    scatter_ax.grid(True, alpha=0.2)
    scatter_fig.tight_layout()
    scatter_fig.savefig(SCATTER_PATH, bbox_inches="tight")
    plt.close(scatter_fig)

    histogram_fig, histogram_ax = plt.subplots(figsize=(10, 6), dpi=200)
    histogram_ax.hist(list(bird_counts.values()), bins=50, color="#4c78a8", edgecolor="white")
    histogram_ax.set_title("Number of Records per Bird")
    histogram_ax.set_xlabel("Records per bird")
    histogram_ax.set_ylabel("Number of birds")
    histogram_ax.grid(True, axis="y", alpha=0.2)
    histogram_fig.tight_layout()
    histogram_fig.savefig(HISTOGRAM_PATH, bbox_inches="tight")
    plt.close(histogram_fig)

    top_20_birds = bird_counts.most_common(20)

    print("Column names:")
    for column in fieldnames:
        print(f"- {column}")

    print("\nDataset shape:")
    print((total_rows, len(fieldnames)))

    print("\nTotal number of rows:")
    print(total_rows)

    print("\nTotal number of unique birds (individual-local-identifier):")
    print(len(bird_counts))

    print("\nMinimum and maximum timestamp:")
    print(f"min={min_timestamp}")
    print(f"max={max_timestamp}")

    print("\nMissing values in key columns:")
    for column, missing_count in missing_counts.items():
        print(f"- {column}: {missing_count}")

    print("\nTop 20 birds by number of records:")
    for bird_id, count in top_20_birds:
        print(f"- {bird_id}: {count}")

    print("\nMinimum and maximum latitude:")
    print(f"min={min_lat}")
    print(f"max={max_lat}")

    print("\nMinimum and maximum longitude:")
    print(f"min={min_lon}")
    print(f"max={max_lon}")

    print("\n10 example rows:")
    for index, example_row in enumerate(example_rows, start=1):
        print(f"{index}. {example_row}")

    print("\nShort summary:")
    print(f"- {summarize_missing(missing_counts, total_rows)}")
    print(f"- {summarize_dominance(top_20_birds, total_rows)}")
    print(f"- {summarize_geography(min_lat, max_lat, min_lon, max_lon, broad_outlier_count, zero_coord_count)}")
    print(f"- {summarize_outliers(broad_outlier_count, zero_coord_count)}")

    print("\nSaved figures:")
    print(f"- {HISTOGRAM_PATH}")
    print(f"- {SCATTER_PATH}")


if __name__ == "__main__":
    main()
