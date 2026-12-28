
def pagerank(graph, damping=0.85, max_iterations=100, tolerance=1e-8):

    # Get all nodes
    nodes = set(graph.keys())

    for links in graph.values():
        nodes.update(links)

    total_nodes = len(nodes)

    if total_nodes == 0:
        return {}

    # Initialize PageRank scores
    scores = {node: 1 / total_nodes for node in nodes}

    for iteration in range(max_iterations):

        new_scores = {
            node: (1 - damping) / total_nodes
            for node in nodes
        }

        # Calculate dangling node score
        dangling_score = sum(
            scores[node]
            for node in nodes
            if len(graph.get(node, [])) == 0
        )

        for node in nodes:
            new_scores[node] += damping * dangling_score / total_nodes

        # Distribute scores through links
        for node in nodes:

            links = graph.get(node, [])

            if len(links) > 0:

                contribution = (
                    damping * scores[node] / len(links)
                )

                for linked_node in links:
                    new_scores[linked_node] += contribution

        # Check convergence
        difference = sum(
            abs(new_scores[node] - scores[node])
            for node in nodes
        )

        scores = new_scores

        if difference < tolerance:
            print("PageRank converged at iteration:", iteration + 1)
            break

    return scores


# Small example graph
if __name__ == "__main__":

    graph = {
        "A": ["B", "C"],
        "B": ["C"],
        "C": ["A"],
        "D": ["C"]
    }

    result = pagerank(graph)

    print("\nPageRank Scores:")

    for paper, score in sorted(
        result.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        print(paper, round(score, 6))
