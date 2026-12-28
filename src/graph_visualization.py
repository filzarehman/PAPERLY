
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import os


def visualize_graph(
    edges_path="results/citation_graph_edges.csv",
    max_nodes=30
):

    # Check whether graph edges exist
    if not os.path.exists(edges_path):
        print("Graph file not found!")
        print("Run graph_builder.py first.")
        return

    # Load citation edges
    df = pd.read_csv(edges_path)

    # Create directed graph
    G = nx.DiGraph()

    for _, row in df.iterrows():
        G.add_edge(row["source"], row["target"])

    if G.number_of_nodes() == 0:
        print("No citation relationships found to visualize.")
        return

    # Select important nodes for readable visualization
    important_nodes = sorted(
        G.nodes(),
        key=lambda node: G.degree(node),
        reverse=True
    )[:max_nodes]

    subgraph = G.subgraph(important_nodes).copy()

    # Calculate node positions
    positions = nx.spring_layout(
        subgraph,
        seed=42,
        k=0.8
    )

    # Draw graph
    plt.figure(figsize=(14, 10))

    nx.draw_networkx_nodes(
        subgraph,
        positions,
        node_size=700,
        node_color="skyblue"
    )

    nx.draw_networkx_edges(
        subgraph,
        positions,
        edge_color="gray",
        arrows=True,
        arrowsize=15,
        connectionstyle="arc3,rad=0.1"
    )

    # Shorten node labels
    labels = {
        node: node.split("/")[-1]
        for node in subgraph.nodes()
    }

    nx.draw_networkx_labels(
        subgraph,
        positions,
        labels=labels,
        font_size=7
    )

    plt.title("Research Paper Citation Network")
    plt.axis("off")
    plt.tight_layout()

    # Save visualization
    os.makedirs("results", exist_ok=True)

    plt.savefig(
        "results/citation_graph.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    print("Graph visualization saved successfully!")
    print("Nodes displayed:", subgraph.number_of_nodes())
    print("Edges displayed:", subgraph.number_of_edges())


if __name__ == "__main__":

    visualize_graph()
