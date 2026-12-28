"""
Research Paper Ranking Using PageRank
Module: Research paper collection and preprocessing

This script downloads research-paper metadata from the OpenAlex API,
cleans missing/duplicate records, and exports dataset.csv.

Install:
    pip install requests pandas

Run:
    python preprocessing.py
    python preprocessing.py --search "deep learning" --limit 100
"""

import argparse
import time
import requests
import pandas as pd

API_URL = "https://api.openalex.org/works"


def get_author_names(authorships):
    """Return author names as a semicolon-separated string."""
    names = []
    for item in authorships or []:
        author = item.get("author") or {}
        name = author.get("display_name")
        if name:
            names.append(name.strip())
    return "; ".join(names)


def fetch_papers(search_term, limit):
    """Fetch paper records from OpenAlex."""
    papers = []
    page = 1
    per_page = min(100, limit)

    while len(papers) < limit:
        params = {
            "search": search_term,
            "per-page": per_page,
            "page": page,
            "select": (
                "id,display_name,authorships,publication_year,"
                "cited_by_count,doi,type,referenced_works"
            ),
            "sort": "cited_by_count:desc",
        }

        response = requests.get(API_URL, params=params, timeout=30)
        response.raise_for_status()
        results = response.json().get("results", [])

        if not results:
            break

        for item in results:
            papers.append({
                "paper_id": item.get("id"),
                "title": item.get("display_name"),
                "authors": get_author_names(item.get("authorships")),
                "publication_year": item.get("publication_year"),
                "citation_count": item.get("cited_by_count", 0),
                "doi": item.get("doi"),
                "paper_type": item.get("type"),
                # IDs of papers cited by this paper (outgoing citation links)
                "referenced_works": "|".join(item.get("referenced_works") or []),
            })

        page += 1
        time.sleep(0.2)

    return papers[:limit]


def clean_dataset(data):
    """Remove unusable records, duplicates, and normalize fields."""
    df = pd.DataFrame(data)

    expected_columns = [
        "paper_id", "title", "authors", "publication_year",
        "citation_count", "doi", "paper_type", "referenced_works"
    ]
    if df.empty:
        return pd.DataFrame(columns=expected_columns)

    # Remove records without a title or unique paper ID.
    df["title"] = df["title"].fillna("").astype(str).str.strip()
    df = df[(df["title"] != "") & df["paper_id"].notna()]

    # Remove duplicate papers using their OpenAlex ID.
    df = df.drop_duplicates(subset=["paper_id"])

    # Normalize missing values and numeric columns.
    for col in ["authors", "doi", "paper_type", "referenced_works"]:
        df[col] = df[col].fillna("")

    df["publication_year"] = pd.to_numeric(
        df["publication_year"], errors="coerce"
    ).astype("Int64")

    df["citation_count"] = pd.to_numeric(
        df["citation_count"], errors="coerce"
    ).fillna(0).astype(int)

    df = df.sort_values(
        by=["citation_count", "title"],
        ascending=[False, True]
    ).reset_index(drop=True)

    return df[expected_columns]


def main():
    parser = argparse.ArgumentParser(
        description="Collect and preprocess research paper metadata."
    )
    parser.add_argument(
        "--search",
        default="machine learning",
        help='Research topic to search (default: "machine learning").'
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Maximum number of papers to collect (default: 100)."
    )
    parser.add_argument(
        "--output",
        default="dataset.csv",
        help="Output CSV filename (default: dataset.csv)."
    )
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")

    print(f"Collecting papers about: {args.search}")
    records = fetch_papers(args.search, args.limit)
    cleaned = clean_dataset(records)
    cleaned.to_csv(args.output, index=False, encoding="utf-8")

    print(f"\nDone! {len(cleaned)} cleaned papers saved to {args.output}")
    print("Columns:", ", ".join(cleaned.columns))
    print("The 'referenced_works' column stores citation links as paper IDs.")


if __name__ == "__main__":
    main()
