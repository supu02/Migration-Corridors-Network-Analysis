#!/usr/bin/env python3

import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("data/processed/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


INPUT_PATH = Path("data/processed/node_centrality_1deg.csv")
OUTPUT_PATH = Path("figures/top_betweenness_nodes_map.png")
TOP_HIGHLIGHT = 15
TOP_LABEL = 10


def load_nodes():
    nodes = []
    with INPUT_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            nodes.append(
                {
                    "node_id": row["node_id"],
                    "lat_bin": int(row["lat_bin"]),
                    "lon_bin": int(row["lon_bin"]),
                    "betweenness_centrality": float(row["betweenness_centrality"]),
                }
            )
    return nodes


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    nodes = load_nodes()
    top_nodes = sorted(
        nodes,
        key=lambda row: (-row["betweenness_centrality"], row["node_id"]),
    )[:TOP_HIGHLIGHT]
    top_label_nodes = top_nodes[:TOP_LABEL]

    plt.figure(figsize=(11, 7), dpi=200)

    plt.scatter(
        [row["lon_bin"] for row in nodes],
        [row["lat_bin"] for row in nodes],
        s=20,
        color="lightgray",
        alpha=0.8,
        label="All nodes",
    )

    plt.scatter(
        [row["lon_bin"] for row in top_nodes],
        [row["lat_bin"] for row in top_nodes],
        s=50,
        color="red",
        alpha=0.95,
        label="Top 15 by betweenness",
        zorder=3,
    )

    for row in top_label_nodes:
        plt.annotate(
            row["node_id"],
            (row["lon_bin"], row["lat_bin"]),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=8,
            color="black",
        )

    plt.xlabel("Longitude bin")
    plt.ylabel("Latitude bin")
    plt.title("Top 15 Nodes by Betweenness Centrality")
    plt.grid(True, alpha=0.2)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_PATH, bbox_inches="tight")
    plt.close()

    print(f"Saved figure: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
