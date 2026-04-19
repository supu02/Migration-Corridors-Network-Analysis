#!/usr/bin/env python3

import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("data/processed/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


NODE_PATH = Path("data/processed/node_table_1deg.csv")
EDGE_CENTRALITY_PATH = Path("data/processed/edge_centrality_1deg.csv")
OUTPUT_PATH = Path("figures/top_edge_betweenness_corridors.png")
TOP_EDGES = 20


def load_node_positions():
    positions = {}
    with NODE_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            positions[row["node_id"]] = (int(row["lon_bin"]), int(row["lat_bin"]))
    return positions


def load_top_edges():
    with EDGE_CENTRALITY_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    return sorted(
        rows,
        key=lambda row: (-float(row["edge_betweenness_centrality"]), row["source"], row["target"]),
    )[:TOP_EDGES]


def linewidth_for_value(value, min_value, max_value):
    if max_value == min_value:
        return 3.0
    scaled = (value - min_value) / (max_value - min_value)
    return 1.5 + 4.5 * scaled


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    positions = load_node_positions()
    top_edges = load_top_edges()

    edge_values = [float(row["edge_betweenness_centrality"]) for row in top_edges]
    min_value = min(edge_values)
    max_value = max(edge_values)

    plt.figure(figsize=(11, 7), dpi=200)

    plt.scatter(
        [lon for lon, lat in positions.values()],
        [lat for lon, lat in positions.values()],
        s=18,
        color="lightgray",
        alpha=0.8,
        zorder=1,
        label="All nodes",
    )

    for row in top_edges:
        source = row["source"]
        target = row["target"]
        value = float(row["edge_betweenness_centrality"])
        source_lon, source_lat = positions[source]
        target_lon, target_lat = positions[target]

        plt.plot(
            [source_lon, target_lon],
            [source_lat, target_lat],
            color="#d62728",
            alpha=0.85,
            linewidth=linewidth_for_value(value, min_value, max_value),
            zorder=2,
        )

    plt.xlabel("Longitude bin")
    plt.ylabel("Latitude bin")
    plt.title("Top 20 Corridors by Edge Betweenness Centrality")
    plt.grid(True, alpha=0.2)
    plt.tight_layout()
    plt.savefig(OUTPUT_PATH, bbox_inches="tight")
    plt.close()

    print(f"Saved figure: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
