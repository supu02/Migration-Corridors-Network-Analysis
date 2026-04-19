#!/usr/bin/env python3

import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("data/processed/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


NODE_PATH = Path("data/processed/node_centrality_1deg.csv")
EDGE_PATH = Path("data/processed/edge_table_1deg.csv")
OUTPUT_PATH = Path("figures/migration_network_visualization.png")


def load_nodes():
    nodes = []
    with NODE_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            nodes.append(
                {
                    "node_id": row["node_id"],
                    "lat_bin": int(row["lat_bin"]),
                    "lon_bin": int(row["lon_bin"]),
                    "pagerank": float(row["pagerank"]),
                }
            )
    return nodes


def load_edges():
    edges = []
    with EDGE_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            edges.append(
                {
                    "source": row["source"],
                    "target": row["target"],
                    "weight": int(row["weight"]),
                }
            )
    return edges


def scale_values(values, min_size, max_size):
    min_value = min(values)
    max_value = max(values)
    if max_value == min_value:
        return [0.5 * (min_size + max_size) for _ in values]

    scaled = []
    for value in values:
        fraction = (value - min_value) / (max_value - min_value)
        scaled.append(min_size + fraction * (max_size - min_size))
    return scaled


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    nodes = load_nodes()
    edges = load_edges()
    positions = {node["node_id"]: (node["lon_bin"], node["lat_bin"]) for node in nodes}

    node_sizes = scale_values([node["pagerank"] for node in nodes], min_size=30, max_size=550)
    edge_widths = scale_values([edge["weight"] for edge in edges], min_size=0.4, max_size=5.0)

    plt.figure(figsize=(12, 8), dpi=220)

    for edge, width in zip(edges, edge_widths):
        source_x, source_y = positions[edge["source"]]
        target_x, target_y = positions[edge["target"]]
        plt.plot(
            [source_x, target_x],
            [source_y, target_y],
            color="#6baed6",
            linewidth=width,
            alpha=0.18,
            solid_capstyle="round",
            zorder=1,
        )

    plt.scatter(
        [positions[node["node_id"]][0] for node in nodes],
        [positions[node["node_id"]][1] for node in nodes],
        s=node_sizes,
        c=[node["pagerank"] for node in nodes],
        cmap="YlOrRd",
        edgecolors="white",
        linewidths=0.4,
        alpha=0.95,
        zorder=2,
    )

    top_label_nodes = sorted(nodes, key=lambda node: (-node["pagerank"], node["node_id"]))[:10]
    for node in top_label_nodes:
        x, y = positions[node["node_id"]]
        plt.annotate(
            node["node_id"],
            (x, y),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=7,
            color="#222222",
            zorder=3,
        )

    plt.xlabel("Longitude bin")
    plt.ylabel("Latitude bin")
    plt.title("Migration Network Visualization (1-Degree Grid)")
    plt.grid(True, alpha=0.15)
    plt.tight_layout()
    plt.savefig(OUTPUT_PATH, bbox_inches="tight")
    plt.close()

    print(f"Saved figure: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
