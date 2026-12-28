
import pandas as pd
from pathlib import Path

try:
    from .pagerank import pagerank
    from .graph_builder import build_expanded_graph
except ImportError:
    from pagerank import pagerank
    from graph_builder import build_expanded_graph


ROOT = Path(__file__).resolve().parents[1]

RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def rank_submitted_work(submitted_work):

    # Build expanded citation network
    graph, records, submitted_id = build_expanded_graph(
        submitted_work
    )

    if not graph:
        raise ValueError("Citation graph is empty.")

    # Calculate PageRank
    scores = pagerank(graph)

    if not scores:
        raise ValueError("PageRank calculation returned no scores.")

    # Create ranking records
    ranking_records = []

    for paper_id, score in scores.items():

        paper = records.get(paper_id, {})

        if hasattr(paper, "to_dict"):
            paper = paper.to_dict()

        if not isinstance(paper, dict):
            paper = {}

        ranking_records.append({

            "paper_id": paper_id,

            "title": paper.get(
                "title",
                "Metadata unavailable"
            ),

            "authors": paper.get(
                "authors",
                "Not available"
            ),

            "publication_year": paper.get(
                "publication_year"
            ),

            "citation_count": paper.get(
                "citation_count",
                0
            ),

            "doi": paper.get(
                "doi",
                ""
            ),

            "pagerank_score": float(score)

        })

    # Sort by PageRank
    ranked_df = pd.DataFrame(ranking_records)

    ranked_df = ranked_df.sort_values(
        by="pagerank_score",
        ascending=False
    ).reset_index(drop=True)

    ranked_df["rank"] = range(
        1,
        len(ranked_df) + 1
    )

    # Save expanded ranking
    output_file = RESULTS_DIR / "expanded_ranked_papers.csv"

    ranked_df.to_csv(
        output_file,
        index=False
    )

    # Find submitted paper
    submitted_rows = ranked_df[
        ranked_df["paper_id"] == submitted_id
    ]

    if submitted_rows.empty:
        raise ValueError(
            "Submitted paper was not found in the ranking."
        )

    submitted_result = submitted_rows.iloc[0].to_dict()

    print("\n========== PAPERLY RESULTS ==========")

    print("Paper:", submitted_result["title"])
    print("Rank:", submitted_result["rank"])
    print("PageRank:", submitted_result["pagerank_score"])

    print("\nTop 10 Papers:")

    print(
        ranked_df[
            ["rank", "title", "pagerank_score"]
        ].head(10).to_string(index=False)
    )

    print("\nSaved:", output_file)

    return submitted_result, ranked_df
