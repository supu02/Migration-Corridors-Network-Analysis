# Identifying Critical Migration Corridors Through Network Analysis

This repository contains our MLNS final project on white stork migration connectivity. The main idea is to turn GPS trajectories into a directed weighted migration network, then study which locations behave like hubs, which ones act as bottlenecks, which corridor chains are structurally important, how the network reacts to node removal, and how northbound and southbound migration differ.

The project uses the **LifeTrack White Stork GPS dataset** and follows a simple, reproducible pipeline from raw tracking points to network analysis and report figures.

## Project overview 🧭

We model migration as a graph:
- spatial locations become nodes
- movements between locations become directed edges
- repeated transitions become edge weights

This gives a more compact view of migration connectivity than raw trajectories alone, and it makes it possible to study structural importance with standard network tools.

## Main questions studied

- Which locations are the main migration hubs?
- Which nodes behave like bottlenecks between otherwise weakly connected parts of the route?
- Which corridors are most important at the edge level?
- How robust is the migration network to random failures versus targeted removal of important nodes?
- Are northbound and southbound migration structurally similar, or do they emphasize different parts of the route?

## Dataset

Main dataset: **LifeTrack White Stork GPS dataset**

- Species: white stork (*Ciconia ciconia*)
- Time span: **2013–2023**
- Individuals: **92 white storks**
- Raw data size: **13.3M GPS points**
- Cleaned 3-hour trajectory table: **201k points**

After preprocessing and graph construction:
- Full migration network: **319 nodes** and **852 edges**
- Seasonal comparison: **northbound vs southbound**
- Robustness setting: **random vs targeted node removal**

## Repository structure

```text
.
├── data/
│   ├── raw/           # raw GPS file, metadata, and source files
│   └── processed/     # cleaned trajectories, node/edge tables, centrality, robustness
├── documents/         # course project description and proposal
├── figures/           # report figures
├── scripts/           # preprocessing, graph construction, analysis, and plotting
├── report.tex         # final LaTeX report
└── report.pdf         # compiled report
```

## Main pipeline steps

The pipeline is intentionally simple:

1. Inspect the raw GPS data.
2. Clean the trajectories and downsample to one point every 3 hours.
3. Create northbound and southbound subsets.
4. Build a first-pass migration graph with **1-degree latitude-longitude bins**.
5. Compute node and edge centrality.
6. Evaluate robustness under node removal.
7. Generate map-based figures and seasonal comparison plots.

## Key results

- Important hubs appear around **(34,-6)**, **(37,-6)**, **(41,0)**, and **(47,8)**.
- Edge betweenness highlights a narrow corridor chain along the **western migration route** through Spain, Morocco, and western Africa.
- **PageRank-based removal** damaged the network most strongly in the robustness experiments.
- The network is much more fragile under **targeted removal** than under random failures.
- **Southbound migration** was broader and more spatially dispersed than northbound migration.
- Northbound and southbound networks share some hubs, but their **bottlenecks differ more strongly**.

## Figures 📊

Main report figures include:

- `migration_network_worldmap.png` — overview of the migration network on a light Europe–Africa map
- `top_betweenness_nodes_map.png` — main bridge-like nodes
- `top_edge_betweenness_corridors.png` — most important corridors
- `largest_component_vs_node_removal.png` — robustness under node removal
- `seasonal_network_comparison.png` — northbound vs southbound comparison

Other generated figures are also stored in `figures/`.

## How to run the code ▶️

The scripts can be run in this order:

```bash
python3 scripts/explore_raw_gps_data.py
python3 scripts/preprocess_tracking_3h.py
python3 scripts/create_seasonal_subsets.py

python3 scripts/build_first_pass_network_1deg.py \
  --input data/processed/cleaned_tracking_3h.csv \
  --suffix ""
python3 scripts/compute_centrality_1deg.py --suffix ""
python3 scripts/evaluate_robustness_1deg.py

python3 scripts/build_first_pass_network_1deg.py \
  --input data/processed/cleaned_tracking_3h_northbound.csv \
  --suffix northbound
python3 scripts/compute_centrality_1deg.py --suffix northbound

python3 scripts/build_first_pass_network_1deg.py \
  --input data/processed/cleaned_tracking_3h_southbound.csv \
  --suffix southbound
python3 scripts/compute_centrality_1deg.py --suffix southbound

python3 scripts/plot_migration_network_worldmap.py
python3 scripts/plot_top_betweenness_nodes_map.py
python3 scripts/plot_top_edge_betweenness_corridors.py
python3 scripts/evaluate_robustness_1deg.py
python3 scripts/create_seasonal_comparison_outputs.py
```

If you only want the final report outputs, the key files are already available in:
- `data/processed/`
- `figures/`
- `report.pdf`

## Main scripts

- `explore_raw_gps_data.py` — first-pass raw data summary and exploratory plots
- `preprocess_tracking_3h.py` — cleaning, outlier filtering, deduplication, and 3-hour downsampling
- `create_seasonal_subsets.py` — March–April northbound and September–October southbound subsets
- `build_first_pass_network_1deg.py` — node/edge table construction with 1-degree bins
- `compute_centrality_1deg.py` — node and edge centrality measures
- `evaluate_robustness_1deg.py` — random vs targeted node-removal experiments
- `plot_migration_network_worldmap.py` — overview map figure
- `plot_top_betweenness_nodes_map.py` — top bottleneck nodes
- `plot_top_edge_betweenness_corridors.py` — top corridor chains
- `create_seasonal_comparison_outputs.py` — seasonal comparison figure and table

## Requirements / packages

The code uses a small set of common Python packages:

- `python>=3.10`
- `matplotlib`
- `networkx`
- `numpy`

Most scripts otherwise rely on the Python standard library (`csv`, `pathlib`, `datetime`, `collections`, `argparse`, `math`, `random`).

## Future work

This project is meant as a clean first-pass network study, so there are a few natural next steps:

- use finer spatial bins
- replace fixed grids with clustering-based location definitions
- detect migration phases at the individual-bird level
- compare the same pipeline across multiple migratory species

## Authors

- **Supriya Malla**
- **Simo Berrada Rekhami**

