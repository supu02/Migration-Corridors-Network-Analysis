#!/usr/bin/env python3

import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("data/processed/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


NORTH_NODE_TABLE = Path("data/processed/node_table_1deg_northbound.csv")
SOUTH_NODE_TABLE = Path("data/processed/node_table_1deg_southbound.csv")
NORTH_EDGE_TABLE = Path("data/processed/edge_table_1deg_northbound.csv")
SOUTH_EDGE_TABLE = Path("data/processed/edge_table_1deg_southbound.csv")
NORTH_CENTRALITY = Path("data/processed/node_centrality_1deg_northbound.csv")
SOUTH_CENTRALITY = Path("data/processed/node_centrality_1deg_southbound.csv")

FIGURE_PATH = Path("figures/seasonal_network_comparison.png")
TABLE_PATH = Path("data/processed/seasonal_comparison_table.csv")


def load_csv_rows(path):
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def seasonal_metrics(node_table_path, edge_table_path, centrality_path):
    node_rows = load_csv_rows(node_table_path)
    edge_rows = load_csv_rows(edge_table_path)
    centrality_rows = load_csv_rows(centrality_path)

    top_weighted_out = max(float(row["weighted_out_degree"]) for row in centrality_rows)
    top_betweenness = max(float(row["betweenness_centrality"]) for row in centrality_rows)
    top_pagerank = max(float(row["pagerank"]) for row in centrality_rows)

    top_hubs = [
        row["node_id"]
        for row in sorted(
            centrality_rows,
            key=lambda row: (-float(row["weighted_out_degree"]), row["node_id"]),
        )[:5]
    ]
    top_bottlenecks = [
        row["node_id"]
        for row in sorted(
            centrality_rows,
            key=lambda row: (-float(row["betweenness_centrality"]), row["node_id"]),
        )[:5]
    ]

    return {
        "number_of_nodes": len(node_rows),
        "number_of_edges": len(edge_rows),
        "top_weighted_out_degree": top_weighted_out,
        "top_betweenness_centrality": top_betweenness,
        "top_pagerank": top_pagerank,
        "top_hubs": top_hubs,
        "top_bottlenecks": top_bottlenecks,
    }


def save_comparison_table(north_metrics, south_metrics):
    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with TABLE_PATH.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = [
            "rank",
            "northbound_hub",
            "southbound_hub",
            "northbound_bottleneck",
            "southbound_bottleneck",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for idx in range(5):
            writer.writerow(
                {
                    "rank": idx + 1,
                    "northbound_hub": north_metrics["top_hubs"][idx],
                    "southbound_hub": south_metrics["top_hubs"][idx],
                    "northbound_bottleneck": north_metrics["top_bottlenecks"][idx],
                    "southbound_bottleneck": south_metrics["top_bottlenecks"][idx],
                }
            )


def create_comparison_figure(north_metrics, south_metrics):
    FIGURE_PATH.parent.mkdir(parents=True, exist_ok=True)

    metric_labels = [
        "Nodes",
        "Edges",
        "Top weighted\nout-degree",
        "Top\nbetweenness",
        "Top\nPageRank",
    ]
    north_values = [
        north_metrics["number_of_nodes"],
        north_metrics["number_of_edges"],
        north_metrics["top_weighted_out_degree"],
        north_metrics["top_betweenness_centrality"],
        north_metrics["top_pagerank"],
    ]
    south_values = [
        south_metrics["number_of_nodes"],
        south_metrics["number_of_edges"],
        south_metrics["top_weighted_out_degree"],
        south_metrics["top_betweenness_centrality"],
        south_metrics["top_pagerank"],
    ]

    x = np.arange(len(metric_labels))
    width = 0.36

    plt.figure(figsize=(10, 6), dpi=220)
    plt.bar(x - width / 2, north_values, width=width, label="Northbound", color="#4c78a8")
    plt.bar(x + width / 2, south_values, width=width, label="Southbound", color="#f58518")

    plt.xticks(x, metric_labels)
    plt.ylabel("Value")
    plt.title("Northbound vs Southbound Migration Network Comparison")
    plt.grid(True, axis="y", alpha=0.2)
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURE_PATH, bbox_inches="tight")
    plt.close()


def main():
    north_metrics = seasonal_metrics(NORTH_NODE_TABLE, NORTH_EDGE_TABLE, NORTH_CENTRALITY)
    south_metrics = seasonal_metrics(SOUTH_NODE_TABLE, SOUTH_EDGE_TABLE, SOUTH_CENTRALITY)

    save_comparison_table(north_metrics, south_metrics)
    create_comparison_figure(north_metrics, south_metrics)

    print(f"Saved figure: {FIGURE_PATH}")
    print(f"Saved table: {TABLE_PATH}")


if __name__ == "__main__":
    main()
