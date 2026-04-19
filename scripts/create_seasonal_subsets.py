#!/usr/bin/env python3

import csv
from datetime import datetime
from pathlib import Path


INPUT_PATH = Path("data/processed/cleaned_tracking_3h.csv")
NORTHBOUND_PATH = Path("data/processed/cleaned_tracking_3h_northbound.csv")
SOUTHBOUND_PATH = Path("data/processed/cleaned_tracking_3h_southbound.csv")

NORTHBOUND_MONTHS = {3, 4}
SOUTHBOUND_MONTHS = {9, 10}


def empty_summary():
    return {
        "rows": 0,
        "bird_ids": set(),
        "min_timestamp": None,
        "max_timestamp": None,
        "min_lat": None,
        "max_lat": None,
        "min_lon": None,
        "max_lon": None,
    }


def update_summary(summary, row):
    timestamp = row["timestamp"]
    lat = float(row["location-lat"])
    lon = float(row["location-long"])
    bird = row["individual-local-identifier"]

    summary["rows"] += 1
    summary["bird_ids"].add(bird)
    summary["min_timestamp"] = timestamp if summary["min_timestamp"] is None else min(summary["min_timestamp"], timestamp)
    summary["max_timestamp"] = timestamp if summary["max_timestamp"] is None else max(summary["max_timestamp"], timestamp)
    summary["min_lat"] = lat if summary["min_lat"] is None else min(summary["min_lat"], lat)
    summary["max_lat"] = lat if summary["max_lat"] is None else max(summary["max_lat"], lat)
    summary["min_lon"] = lon if summary["min_lon"] is None else min(summary["min_lon"], lon)
    summary["max_lon"] = lon if summary["max_lon"] is None else max(summary["max_lon"], lon)


def main():
    NORTHBOUND_PATH.parent.mkdir(parents=True, exist_ok=True)

    northbound_summary = empty_summary()
    southbound_summary = empty_summary()

    with INPUT_PATH.open("r", encoding="utf-8", newline="") as input_handle, \
        NORTHBOUND_PATH.open("w", encoding="utf-8", newline="") as north_handle, \
        SOUTHBOUND_PATH.open("w", encoding="utf-8", newline="") as south_handle:

        reader = csv.DictReader(input_handle)
        fieldnames = reader.fieldnames
        north_writer = csv.DictWriter(north_handle, fieldnames=fieldnames)
        south_writer = csv.DictWriter(south_handle, fieldnames=fieldnames)

        north_writer.writeheader()
        south_writer.writeheader()

        for row in reader:
            timestamp = datetime.fromisoformat(row["timestamp"])
            month = timestamp.month

            if month in NORTHBOUND_MONTHS:
                north_writer.writerow(row)
                update_summary(northbound_summary, row)

            if month in SOUTHBOUND_MONTHS:
                south_writer.writerow(row)
                update_summary(southbound_summary, row)

    print("Seasonal subset summary:")
    print("- northbound migration subset:")
    print(f"  - rows: {northbound_summary['rows']}")
    print(f"  - unique birds: {len(northbound_summary['bird_ids'])}")
    print(
        f"  - timestamp range: {northbound_summary['min_timestamp']} to {northbound_summary['max_timestamp']}"
    )
    print(f"  - latitude range: {northbound_summary['min_lat']} to {northbound_summary['max_lat']}")
    print(f"  - longitude range: {northbound_summary['min_lon']} to {northbound_summary['max_lon']}")

    print("- southbound migration subset:")
    print(f"  - rows: {southbound_summary['rows']}")
    print(f"  - unique birds: {len(southbound_summary['bird_ids'])}")
    print(
        f"  - timestamp range: {southbound_summary['min_timestamp']} to {southbound_summary['max_timestamp']}"
    )
    print(f"  - latitude range: {southbound_summary['min_lat']} to {southbound_summary['max_lat']}")
    print(f"  - longitude range: {southbound_summary['min_lon']} to {southbound_summary['max_lon']}")

    print(f"- saved northbound subset: {NORTHBOUND_PATH}")
    print(f"- saved southbound subset: {SOUTHBOUND_PATH}")


if __name__ == "__main__":
    main()
