#!/usr/bin/env python3

import csv
import math
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("data/processed/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import Polygon


NODE_CENTRALITY_PATH = Path("data/processed/node_centrality_1deg.csv")
EDGE_TABLE_PATH = Path("data/processed/edge_table_1deg.csv")
OUTPUT_PATH = Path("figures/migration_network_worldmap.png")
STORK_IMAGE_PATH = Path("data/raw/Ringed_white_stork.jpg")


def load_nodes():
    nodes = []
    with NODE_CENTRALITY_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            nodes.append(
                {
                    "node_id": row["node_id"],
                    "lon": int(row["lon_bin"]),
                    "lat": int(row["lat_bin"]),
                    "pagerank": float(row["pagerank"]),
                    "visit_count": int(row["visit_count"]),
                }
            )
    return nodes


def load_edges():
    edges = []
    with EDGE_TABLE_PATH.open("r", encoding="utf-8", newline="") as handle:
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


def rescale(values, min_size, max_size, transform=None):
    scaled_values = [transform(v) if transform else v for v in values]
    min_value = min(scaled_values)
    max_value = max(scaled_values)
    if math.isclose(min_value, max_value):
        return [0.5 * (min_size + max_size) for _ in scaled_values]

    out = []
    for value in scaled_values:
        fraction = (value - min_value) / (max_value - min_value)
        out.append(min_size + fraction * (max_size - min_size))
    return out


def draw_background(ax):
    ax.set_facecolor("#eaf3f8")

    land_color = "#f4f1e8"
    coast_color = "#d7d1c4"

    africa = [
        (-17, 35), (-10, 36), (-6, 35), (-5, 34), (-1, 35), (6, 36), (10, 36),
        (15, 33), (20, 31), (25, 30), (32, 31), (34, 28), (36, 24), (39, 20),
        (43, 13), (50, 11), (51, 5), (49, -3), (45, -12), (39, -22), (32, -29),
        (24, -33), (15, -34), (8, -33), (2, -32), (-5, -28), (-9, -20), (-13, -5),
        (-16, 8), (-17, 18), (-16, 28), (-17, 35),
    ]
    europe = [
        (-11, 36), (-9, 43), (-6, 45), (-5, 48), (-1, 49), (2, 50), (7, 54), (12, 55),
        (17, 54), (20, 52), (24, 49), (27, 46), (30, 42), (28, 40), (23, 38), (19, 40),
        (15, 42), (12, 45), (10, 44), (8, 43), (5, 43), (1, 42), (-4, 43), (-7, 41),
        (-9, 39), (-11, 36),
    ]
    uk = [(-8, 50), (-7, 55), (-4, 58), (-1, 57), (0, 54), (-2, 51), (-5, 50), (-8, 50)]
    arabia = [(32, 31), (36, 31), (45, 29), (56, 24), (57, 18), (52, 16), (46, 14), (42, 16), (38, 21), (34, 26), (32, 31)]

    for polygon in [africa, europe, uk, arabia]:
        ax.add_patch(
            Polygon(
                polygon,
                closed=True,
                facecolor=land_color,
                edgecolor=coast_color,
                linewidth=0.8,
                zorder=0,
            )
        )

    for lon in range(-20, 25, 10):
        ax.axvline(lon, color="white", linewidth=0.6, alpha=0.6, zorder=-1)
    for lat in range(10, 60, 10):
        ax.axhline(lat, color="white", linewidth=0.6, alpha=0.6, zorder=-1)

    ax.set_xlim(-20, 20)
    ax.set_ylim(8, 55)


def add_stork_photo(fig):
    if not STORK_IMAGE_PATH.exists():
        return

    image = mpimg.imread(STORK_IMAGE_PATH)
    inset_ax = fig.add_axes([0.06, 0.72, 0.12, 0.20], zorder=10)
    inset_ax.imshow(image)
    inset_ax.set_xticks([])
    inset_ax.set_yticks([])
    for spine in inset_ax.spines.values():
        spine.set_edgecolor("white")
        spine.set_linewidth(1.2)
    inset_ax.patch.set_alpha(0.96)


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    nodes = load_nodes()
    edges = load_edges()
    positions = {node["node_id"]: (node["lon"], node["lat"]) for node in nodes}

    node_sizes = rescale(
        [node["pagerank"] for node in nodes],
        min_size=16,
        max_size=180,
        transform=lambda value: math.sqrt(value),
    )
    edge_widths = rescale(
        [edge["weight"] for edge in edges],
        min_size=0.25,
        max_size=2.4,
        transform=lambda value: math.sqrt(value),
    )

    top_weight_threshold = sorted([edge["weight"] for edge in edges], reverse=True)[24]

    fig, ax = plt.subplots(figsize=(11.5, 7.2), dpi=240)
    draw_background(ax)

    for edge, width in zip(edges, edge_widths):
        source_x, source_y = positions[edge["source"]]
        target_x, target_y = positions[edge["target"]]

        is_top_corridor = edge["weight"] >= top_weight_threshold
        ax.plot(
            [source_x, target_x],
            [source_y, target_y],
            color="#4f86c6" if is_top_corridor else "#7baed8",
            linewidth=width * (1.18 if is_top_corridor else 1.0),
            alpha=0.28 if is_top_corridor else 0.12,
            solid_capstyle="round",
            zorder=1,
        )

    scatter = ax.scatter(
        [positions[node["node_id"]][0] for node in nodes],
        [positions[node["node_id"]][1] for node in nodes],
        s=node_sizes,
        c=[node["pagerank"] for node in nodes],
        cmap="YlOrRd",
        edgecolors="white",
        linewidths=0.35,
        alpha=0.95,
        zorder=2,
    )

    top_nodes = sorted(nodes, key=lambda node: (-node["pagerank"], node["node_id"]))[:8]
    for node in top_nodes:
        x, y = positions[node["node_id"]]
        ax.annotate(
            node["node_id"],
            (x, y),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=7,
            color="#333333",
            zorder=3,
        )

    add_stork_photo(fig)

    ax.set_title("White Stork Migration Network on a Europe-Africa Map", fontsize=14, pad=10)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    cbar = fig.colorbar(scatter, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("PageRank", rotation=90)
    cbar.outline.set_linewidth(0.6)

    plt.tight_layout()
    plt.savefig(OUTPUT_PATH, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved figure: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
