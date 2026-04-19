#!/usr/bin/env python3

import argparse
import csv
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


DEFAULT_INPUT_PATH = Path("data/processed/cleaned_tracking_3h.csv")
DEFAULT_NODE_OUTPUT_PATH = Path("data/processed/node_table_1deg.csv")
DEFAULT_EDGE_OUTPUT_PATH = Path("data/processed/edge_table_1deg.csv")


def parse_timestamp(value):
    return datetime.fromisoformat(value.strip())


def bin_coordinate(value):
    return int(math.floor(float(value)))


def node_id_from_bins(lat_bin, lon_bin):
    return f"lat_{lat_bin}_lon_{lon_bin}"


def output_path_with_suffix(base_path, suffix):
    if not suffix:
        return base_path
    return base_path.with_name(f"{base_path.stem}_{suffix}{base_path.suffix}")


def parse_args():
    parser = argparse.ArgumentParser(description="Build a first-pass 1-degree migration network.")
    parser.add_argument(
        "--input-csv",
        default=str(DEFAULT_INPUT_PATH),
        help="Input cleaned tracking CSV path.",
    )
    parser.add_argument(
        "--output-suffix",
        default="",
        help="Suffix to append to output filenames.",
    )
    return parser.parse_args()


def load_points_by_bird(input_path):
    points_by_bird = defaultdict(list)

    with input_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            bird_id = row["individual-local-identifier"].strip()
            timestamp = parse_timestamp(row["timestamp"])
            lat = float(row["location-lat"])
            lon = float(row["location-long"])
            points_by_bird[bird_id].append((timestamp, lat, lon))

    return points_by_bird


def build_network(points_by_bird):
    node_visit_counts = Counter()
    edge_weights = Counter()
    self_transitions_removed = 0
    transitions_used = 0

    for points in points_by_bird.values():
        points.sort(key=lambda item: item[0])

        previous_node_id = None
        for timestamp, lat, lon in points:
            lat_bin = bin_coordinate(lat)
            lon_bin = bin_coordinate(lon)
            node_id = node_id_from_bins(lat_bin, lon_bin)

            node_visit_counts[(node_id, lat_bin, lon_bin)] += 1

            if previous_node_id is not None:
                if previous_node_id == node_id:
                    self_transitions_removed += 1
                else:
                    edge_weights[(previous_node_id, node_id)] += 1
                    transitions_used += 1

            previous_node_id = node_id

    return node_visit_counts, edge_weights, self_transitions_removed, transitions_used


def save_node_table(node_visit_counts, node_output_path):
    node_output_path.parent.mkdir(parents=True, exist_ok=True)

    sorted_nodes = sorted(
        node_visit_counts.items(),
        key=lambda item: (-item[1], item[0][1], item[0][2]),
    )

    with node_output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["node_id", "lat_bin", "lon_bin", "visit_count"])
        for (node_id, lat_bin, lon_bin), visit_count in sorted_nodes:
            writer.writerow([node_id, lat_bin, lon_bin, visit_count])

    return sorted_nodes


def save_edge_table(edge_weights, edge_output_path):
    sorted_edges = sorted(
        edge_weights.items(),
        key=lambda item: (-item[1], item[0][0], item[0][1]),
    )

    with edge_output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source", "target", "weight"])
        for (source, target), weight in sorted_edges:
            writer.writerow([source, target, weight])

    return sorted_edges


def main():
    args = parse_args()
    input_path = Path(args.input_csv)
    node_output_path = output_path_with_suffix(DEFAULT_NODE_OUTPUT_PATH, args.output_suffix)
    edge_output_path = output_path_with_suffix(DEFAULT_EDGE_OUTPUT_PATH, args.output_suffix)

    points_by_bird = load_points_by_bird(input_path)
    node_visit_counts, edge_weights, self_transitions_removed, transitions_used = build_network(points_by_bird)
    sorted_nodes = save_node_table(node_visit_counts, node_output_path)
    sorted_edges = save_edge_table(edge_weights, edge_output_path)

    print("First-pass migration network summary:")
    print(f"- number of nodes: {len(sorted_nodes)}")
    print(f"- number of edges: {len(sorted_edges)}")

    print("- top 20 nodes by visit_count:")
    for (node_id, lat_bin, lon_bin), visit_count in sorted_nodes[:20]:
        print(f"  - {node_id} (lat_bin={lat_bin}, lon_bin={lon_bin}): {visit_count}")

    print("- top 20 edges by weight:")
    for (source, target), weight in sorted_edges[:20]:
        print(f"  - {source} -> {target}: {weight}")

    print(f"- number of self-transitions removed: {self_transitions_removed}")
    print(f"- number of transitions used: {transitions_used}")
    print(f"- saved node table: {node_output_path}")
    print(f"- saved edge table: {edge_output_path}")


if __name__ == "__main__":
    main()
