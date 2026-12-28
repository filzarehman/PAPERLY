
import json
import pandas as pd
from pathlib import Path

try:
    from .openalex_client import (
        get_work_metadata,
        get_works_by_ids,
        get_citing_works
    )
except ImportError:
    from openalex_client import (
        get_work_metadata,
        get_works_by_ids,
        get_citing_works
    )


ROOT = Path(__file__).resolve().parents[1]
DATASET_FILE = ROOT / "data" / "dataset.csv"
RESULTS_DIR = ROOT / "results"


def build_base_graph():
    """Load the original dataset without modifying it."""

    df = pd.read_csv(DATASET_FILE)

    graph = {}
    records = {}

    for _, row in df.iterrows():
        paper_id = str(row["paper_id"]).strip()

        if not paper_id or paper_id == "nan":
            continue

        references = str(row.get("referenced_works", ""))

        links = [
            ref.strip()
            for ref in references.split("|")
            if ref.strip() and ref.strip() != "nan"
        ]

        graph[paper_id] = links

        records[paper_id] = row.to_dict()

    return graph, records


def build_expanded_graph(submitted_work):
    """
    Expand the original citation graph with a newly submitted
    OpenAlex paper, its references and available citing papers.
    """

    RESULTS_DIR.mkdir(exist_ok=True)

    # Load original network
    graph, records = build_base_graph()

    submitted_id = submitted_work.get("id")

    if not submitted_id:
        raise ValueError("Submitted paper has no OpenAlex ID.")

    submitted_metadata = get_work_metadata(submitted_work)

    submitted_id = submitted_metadata["paper_id"]

    # Collect reference IDs
    reference_ids = submitted_metadata["referenced_works"]

    # Retrieve available papers that cite the submitted paper
    try:
        citing_works = get_citing_works(
            submitted_id,
            limit=100
        )
    except Exception as error:
        print("Citing-paper retrieval warning:", error)
        citing_works = []

    # Collect reference and citing-paper IDs
    citing_ids = [
        work.get("id")
        for work in citing_works
        if work.get("id")
    ]

    all_ids = reference_ids + citing_ids

    # Retrieve external paper metadata
    try:
        external_works = get_works_by_ids(all_ids)
    except Exception as error:
        print("Reference retrieval warning:", error)
        external_works = []

    # Combine submitted paper and retrieved papers
    all_works = [submitted_work] + external_works

    # Add retrieved works to metadata records
    for work in all_works:

        metadata = get_work_metadata(work)
        paper_id = metadata["paper_id"]

        if not paper_id:
            continue

        records[paper_id] = metadata

        # Add citation connections
        graph[paper_id] = metadata["referenced_works"]

    # Make sure all referenced nodes exist
    all_nodes = set(graph.keys())

    for links in graph.values():
        all_nodes.update(links)

    for node in all_nodes:
        graph.setdefault(node, [])

    # Save expanded graph
    graph_path = RESULTS_DIR / "expanded_citation_graph.json"

    with open(graph_path, "w", encoding="utf-8") as file:
        json.dump(graph, file, indent=4)

    # Save expanded paper metadata
    metadata_df = pd.DataFrame(records.values())

    metadata_df.to_csv(
        RESULTS_DIR / "expanded_papers.csv",
        index=False
    )

    # Save expanded edges
    edges = []

    for source, targets in graph.items():
        for target in targets:
            edges.append({
                "source": source,
                "target": target
            })

    pd.DataFrame(
        edges,
        columns=["source", "target"]
    ).to_csv(
        RESULTS_DIR / "expanded_citation_edges.csv",
        index=False
    )

    print("\nExpanded citation graph created!")
    print("Total nodes:", len(graph))
    print("Total edges:", len(edges))
    print("External works retrieved:", len(external_works))
    print("Submitted paper:", submitted_metadata["title"])

    return graph, records, submitted_id
