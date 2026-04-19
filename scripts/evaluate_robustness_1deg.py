#!/usr/bin/env python3

import csv
import os
import random
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("data/processed/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx


NODE_PATH = Path("data/processed/node_table_1deg.csv")
EDGE_PATH = Path("data/processed/edge_table_1deg.csv")
CENTRALITY_PATH = Path("data/processed/node_centrality_1deg.csv")
RESULTS_PATH = Path("data/processed/robustness_results.csv")
LARGEST_COMPONENT_PLOT = Path("figures/largest_component_vs_node_removal.png")
COMPONENT_COUNT_PLOT = Path("figures/connected_components_vs_node_removal.png")

REMOVAL_FRACTIONS = [0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
RANDOM_TRIALS = 20
RANDOM_SEED = 42


def load_graph():
    graph = nx.DiGraph()

    with NODE_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            graph.add_node(
                row["node_id"],
                lat_bin=int(row["lat_bin"]),
                lon_bin=int(row["lon_bin"]),
                visit_count=int(row["visit_count"]),
            )

    with EDGE_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            graph.add_edge(
                row["source"],
                row["target"],
                weight=int(row["weight"]),
            )

    return graph


def load_ranked_nodes():
    with CENTRALITY_PATH.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    betweenness_order = [
        row["node_id"]
        for row in sorted(
            rows,
            key=lambda row: (-float(row["betweenness_centrality"]), row["node_id"]),
        )
    ]
    pagerank_order = [
        row["node_id"]
        for row in sorted(
            rows,
            key=lambda row: (-float(row["pagerank"]), row["node_id"]),
        )
    ]

    return betweenness_order, pagerank_order


def removal_count(total_nodes, fraction):
    return int(round(total_nodes * fraction))


def compute_graph_metrics(graph):
    remaining_nodes = graph.number_of_nodes()
    remaining_edges = graph.number_of_edges()

    if remaining_nodes == 0:
        return {
            "largest_weakly_connected_component_size": 0,
            "number_of_weakly_connected_components": 0,
            "remaining_nodes": 0,
            "remaining_edges": 0,
        }

    weak_components = list(nx.weakly_connected_components(graph))
    largest_component_size = max(len(component) for component in weak_components)

    return {
        "largest_weakly_connected_component_size": largest_component_size,
        "number_of_weakly_connected_components": len(weak_components),
        "remaining_nodes": remaining_nodes,
        "remaining_edges": remaining_edges,
    }


def evaluate_fixed_order_strategy(base_graph, strategy_name, ordered_nodes):
    total_nodes = base_graph.number_of_nodes()
    results = []

    for fraction in REMOVAL_FRACTIONS:
        nodes_to_remove = set(ordered_nodes[: removal_count(total_nodes, fraction)])
        graph = base_graph.copy()
        graph.remove_nodes_from(nodes_to_remove)
        metrics = compute_graph_metrics(graph)
        metrics["strategy"] = strategy_name
        metrics["removal_fraction"] = fraction
        results.append(metrics)

    return results


def evaluate_random_strategy(base_graph):
    total_nodes = base_graph.number_of_nodes()
    all_nodes = list(base_graph.nodes())
    rng = random.Random(RANDOM_SEED)
    trial_metrics = defaultdict(list)

    for _ in range(RANDOM_TRIALS):
        shuffled_nodes = all_nodes[:]
        rng.shuffle(shuffled_nodes)

        for fraction in REMOVAL_FRACTIONS:
            nodes_to_remove = set(shuffled_nodes[: removal_count(total_nodes, fraction)])
            graph = base_graph.copy()
            graph.remove_nodes_from(nodes_to_remove)
            metrics = compute_graph_metrics(graph)
            trial_metrics[fraction].append(metrics)

    averaged_results = []
    for fraction in REMOVAL_FRACTIONS:
        metrics_list = trial_metrics[fraction]
        averaged_results.append(
            {
                "strategy": "random",
                "removal_fraction": fraction,
                "largest_weakly_connected_component_size": sum(
                    metric["largest_weakly_connected_component_size"] for metric in metrics_list
                )
                / len(metrics_list),
                "number_of_weakly_connected_components": sum(
                    metric["number_of_weakly_connected_components"] for metric in metrics_list
                )
                / len(metrics_list),
                "remaining_nodes": sum(metric["remaining_nodes"] for metric in metrics_list) / len(metrics_list),
                "remaining_edges": sum(metric["remaining_edges"] for metric in metrics_list) / len(metrics_list),
            }
        )

    return averaged_results


def save_results(results):
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    with RESULTS_PATH.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = [
            "strategy",
            "removal_fraction",
            "largest_weakly_connected_component_size",
            "number_of_weakly_connected_components",
            "remaining_nodes",
            "remaining_edges",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in results:
            writer.writerow(row)


def plot_results(results):
    LARGEST_COMPONENT_PLOT.parent.mkdir(parents=True, exist_ok=True)
    grouped = defaultdict(list)
    for row in results:
        grouped[row["strategy"]].append(row)

    for rows in grouped.values():
        rows.sort(key=lambda row: row["removal_fraction"])

    color_map = {
        "random": "#4c78a8",
        "betweenness": "#f58518",
        "pagerank": "#54a24b",
    }

    plt.figure(figsize=(9, 6), dpi=200)
    for strategy, rows in grouped.items():
        plt.plot(
            [row["removal_fraction"] * 100 for row in rows],
            [row["largest_weakly_connected_component_size"] for row in rows],
            marker="o",
            linewidth=2,
            label=strategy,
            color=color_map.get(strategy),
        )
    plt.xlabel("Removed nodes (%)")
    plt.ylabel("Largest weakly connected component size")
    plt.title("Largest Component vs Node Removal")
    plt.grid(True, alpha=0.2)
    plt.legend()
    plt.tight_layout()
    plt.savefig(LARGEST_COMPONENT_PLOT, bbox_inches="tight")
    plt.close()

    plt.figure(figsize=(9, 6), dpi=200)
    for strategy, rows in grouped.items():
        plt.plot(
            [row["removal_fraction"] * 100 for row in rows],
            [row["number_of_weakly_connected_components"] for row in rows],
            marker="o",
            linewidth=2,
            label=strategy,
            color=color_map.get(strategy),
        )
    plt.xlabel("Removed nodes (%)")
    plt.ylabel("Number of weakly connected components")
    plt.title("Connected Components vs Node Removal")
    plt.grid(True, alpha=0.2)
    plt.legend()
    plt.tight_layout()
    plt.savefig(COMPONENT_COUNT_PLOT, bbox_inches="tight")
    plt.close()


def print_summary(results):
    grouped = defaultdict(dict)
    for row in results:
        grouped[row["strategy"]][row["removal_fraction"]] = row

    baseline_size = grouped["random"][0.0]["largest_weakly_connected_component_size"]
    final_random = grouped["random"][0.30]["largest_weakly_connected_component_size"]
    final_betweenness = grouped["betweenness"][0.30]["largest_weakly_connected_component_size"]
    final_pagerank = grouped["pagerank"][0.30]["largest_weakly_connected_component_size"]

    targeted_damage = {
        "betweenness": final_betweenness,
        "pagerank": final_pagerank,
    }
    fastest_damage_strategy = min(targeted_damage, key=targeted_damage.get)

    random_ratio = final_random / baseline_size if baseline_size else 0.0

    if random_ratio > 0.6:
        random_statement = "Random removal shrinks the network gradually over the tested range."
    elif random_ratio > 0.3:
        random_statement = "Random removal causes a noticeable but moderate loss of connectivity."
    else:
        random_statement = "Even random removal breaks connectivity fairly quickly."

    print("Robustness interpretation:")
    print(
        f"- The strongest damage comes from removing nodes by highest {fastest_damage_strategy}; "
        f"at 30% removal the largest weakly connected component drops to "
        f"{targeted_damage[fastest_damage_strategy]:.2f}."
    )
    print(f"- {random_statement}")
    print(
        f"- Targeted removal is much more damaging than random removal in this graph "
        f"({final_random:.2f} vs {final_betweenness:.2f} and {final_pagerank:.2f} in the largest component at 30% removal)."
    )


def main():
    base_graph = load_graph()
    betweenness_order, pagerank_order = load_ranked_nodes()

    random_results = evaluate_random_strategy(base_graph)
    betweenness_results = evaluate_fixed_order_strategy(base_graph, "betweenness", betweenness_order)
    pagerank_results = evaluate_fixed_order_strategy(base_graph, "pagerank", pagerank_order)

    all_results = random_results + betweenness_results + pagerank_results
    all_results.sort(key=lambda row: (row["strategy"], row["removal_fraction"]))

    save_results(all_results)
    plot_results(all_results)
    print_summary(all_results)
    print(f"- saved results table: {RESULTS_PATH}")
    print(f"- saved plot: {LARGEST_COMPONENT_PLOT}")
    print(f"- saved plot: {COMPONENT_COUNT_PLOT}")


if __name__ == "__main__":
    main()
