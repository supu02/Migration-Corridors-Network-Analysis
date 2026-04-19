#!/usr/bin/env python3

import argparse
import csv
from pathlib import Path

import networkx as nx


DEFAULT_NODE_INPUT_PATH = Path("data/processed/node_table_1deg.csv")
DEFAULT_EDGE_INPUT_PATH = Path("data/processed/edge_table_1deg.csv")
DEFAULT_NODE_OUTPUT_PATH = Path("data/processed/node_centrality_1deg.csv")
DEFAULT_EDGE_OUTPUT_PATH = Path("data/processed/edge_centrality_1deg.csv")


def output_path_with_suffix(base_path, suffix):
    if not suffix:
        return base_path
    return base_path.with_name(f"{base_path.stem}_{suffix}{base_path.suffix}")


def parse_args():
    parser = argparse.ArgumentParser(description="Compute centrality for a 1-degree migration network.")
    parser.add_argument(
        "--node-input",
        default=str(DEFAULT_NODE_INPUT_PATH),
        help="Input node table CSV path.",
    )
    parser.add_argument(
        "--edge-input",
        default=str(DEFAULT_EDGE_INPUT_PATH),
        help="Input edge table CSV path.",
    )
    parser.add_argument(
        "--output-suffix",
        default="",
        help="Suffix to append to output filenames.",
    )
    return parser.parse_args()


def load_node_rows(node_input_path):
    node_rows = []
    with node_input_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            node_rows.append(
                {
                    "node_id": row["node_id"],
                    "lat_bin": int(row["lat_bin"]),
                    "lon_bin": int(row["lon_bin"]),
                    "visit_count": int(row["visit_count"]),
                }
            )
    return node_rows


def load_edge_rows(edge_input_path):
    edge_rows = []
    with edge_input_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            edge_rows.append(
                {
                    "source": row["source"],
                    "target": row["target"],
                    "weight": int(row["weight"]),
                }
            )
    return edge_rows


def build_graph(node_rows, edge_rows):
    graph = nx.DiGraph()

    for row in node_rows:
        graph.add_node(
            row["node_id"],
            lat_bin=row["lat_bin"],
            lon_bin=row["lon_bin"],
            visit_count=row["visit_count"],
        )

    for row in edge_rows:
        weight = row["weight"]
        graph.add_edge(
            row["source"],
            row["target"],
            weight=weight,
            # Stronger corridors should count as shorter paths in betweenness.
            inverse_weight=1.0 / weight,
        )

    return graph


def compute_node_metrics(graph):
    in_degree = dict(graph.in_degree())
    out_degree = dict(graph.out_degree())
    weighted_in_degree = dict(graph.in_degree(weight="weight"))
    weighted_out_degree = dict(graph.out_degree(weight="weight"))
    betweenness = nx.betweenness_centrality(graph, weight="inverse_weight", normalized=True)
    pagerank = compute_weighted_pagerank(graph)

    return {
        "in_degree": in_degree,
        "out_degree": out_degree,
        "weighted_in_degree": weighted_in_degree,
        "weighted_out_degree": weighted_out_degree,
        "betweenness_centrality": betweenness,
        "pagerank": pagerank,
    }


def compute_weighted_pagerank(graph, alpha=0.85, max_iter=100, tol=1.0e-6):
    nodes = list(graph.nodes())
    node_count = len(nodes)
    if node_count == 0:
        return {}

    # Keep PageRank local so the script does not depend on SciPy.
    ranks = {node: 1.0 / node_count for node in nodes}
    out_weight_sum = {
        node: sum(data["weight"] for _, _, data in graph.out_edges(node, data=True))
        for node in nodes
    }

    for _ in range(max_iter):
        new_ranks = {node: (1.0 - alpha) / node_count for node in nodes}

        dangling_mass = sum(ranks[node] for node in nodes if out_weight_sum[node] == 0)
        dangling_share = alpha * dangling_mass / node_count
        for node in nodes:
            new_ranks[node] += dangling_share

        for source, target, data in graph.edges(data=True):
            if out_weight_sum[source] == 0:
                continue
            contribution = alpha * ranks[source] * (data["weight"] / out_weight_sum[source])
            new_ranks[target] += contribution

        error = sum(abs(new_ranks[node] - ranks[node]) for node in nodes)
        ranks = new_ranks
        if error < node_count * tol:
            break

    total = sum(ranks.values())
    if total != 0:
        ranks = {node: value / total for node, value in ranks.items()}

    return ranks


def compute_edge_metrics(graph):
    return nx.edge_betweenness_centrality(graph, weight="inverse_weight", normalized=True)


def save_node_results(node_rows, node_metrics, node_output_path):
    rows = []

    for row in node_rows:
        node_id = row["node_id"]
        rows.append(
            {
                "node_id": node_id,
                "lat_bin": row["lat_bin"],
                "lon_bin": row["lon_bin"],
                "visit_count": row["visit_count"],
                "in_degree": node_metrics["in_degree"][node_id],
                "out_degree": node_metrics["out_degree"][node_id],
                "weighted_in_degree": node_metrics["weighted_in_degree"][node_id],
                "weighted_out_degree": node_metrics["weighted_out_degree"][node_id],
                "betweenness_centrality": node_metrics["betweenness_centrality"][node_id],
                "pagerank": node_metrics["pagerank"][node_id],
            }
        )

    with node_output_path.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = [
            "node_id",
            "lat_bin",
            "lon_bin",
            "visit_count",
            "in_degree",
            "out_degree",
            "weighted_in_degree",
            "weighted_out_degree",
            "betweenness_centrality",
            "pagerank",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return rows


def save_edge_results(edge_rows, edge_betweenness, edge_output_path):
    rows = []

    for row in edge_rows:
        source = row["source"]
        target = row["target"]
        rows.append(
            {
                "source": source,
                "target": target,
                "weight": row["weight"],
                "edge_betweenness_centrality": edge_betweenness[(source, target)],
            }
        )

    with edge_output_path.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = ["source", "target", "weight", "edge_betweenness_centrality"]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return rows


def print_top_nodes(rows, key_name, top_n=20):
    sorted_rows = sorted(rows, key=lambda row: (-row[key_name], row["node_id"]))
    print(f"- top {top_n} nodes by {key_name}:")
    for row in sorted_rows[:top_n]:
        print(f"  - {row['node_id']}: {row[key_name]}")


def print_top_edges(rows, key_name, top_n=20):
    sorted_rows = sorted(rows, key=lambda row: (-row[key_name], row["source"], row["target"]))
    print(f"- top {top_n} edges by {key_name}:")
    for row in sorted_rows[:top_n]:
        print(f"  - {row['source']} -> {row['target']}: {row[key_name]}")


def main():
    args = parse_args()
    node_input_path = Path(args.node_input)
    edge_input_path = Path(args.edge_input)
    node_output_path = output_path_with_suffix(DEFAULT_NODE_OUTPUT_PATH, args.output_suffix)
    edge_output_path = output_path_with_suffix(DEFAULT_EDGE_OUTPUT_PATH, args.output_suffix)

    node_rows = load_node_rows(node_input_path)
    edge_rows = load_edge_rows(edge_input_path)
    graph = build_graph(node_rows, edge_rows)

    node_metrics = compute_node_metrics(graph)
    edge_betweenness = compute_edge_metrics(graph)

    node_results = save_node_results(node_rows, node_metrics, node_output_path)
    edge_results = save_edge_results(edge_rows, edge_betweenness, edge_output_path)

    print("Centrality summary for 1-degree migration network:")
    print_top_nodes(node_results, "weighted_out_degree")
    print_top_nodes(node_results, "betweenness_centrality")
    print_top_nodes(node_results, "pagerank")
    print_top_edges(edge_results, "edge_betweenness_centrality")
    print(f"- saved node centrality table: {node_output_path}")
    print(f"- saved edge centrality table: {edge_output_path}")


if __name__ == "__main__":
    main()
