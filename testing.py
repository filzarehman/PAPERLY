
import sys
import unittest
import subprocess
from pathlib import Path

import pandas as pd

# Allow importing pagerank.py from src
ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

sys.path.insert(0, str(SRC))

from pagerank import pagerank


class TestResearchPaperRanking(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.dataset_path = ROOT / "data" / "dataset.csv"

        if not cls.dataset_path.exists():
            cls.dataset_path = ROOT / "dataset.csv"

        cls.graph_path = ROOT / "results" / "citation_graph.json"
        cls.ranking_path = ROOT / "results" / "ranked_papers.csv"

        # Generate graph and ranking before testing
        graph_result = subprocess.run(
            [sys.executable, str(SRC / "graph_builder.py")],
            cwd=ROOT,
            capture_output=True,
            text=True
        )

        if graph_result.returncode != 0:
            raise RuntimeError(graph_result.stderr)

        ranking_result = subprocess.run(
            [sys.executable, str(SRC / "ranking.py")],
            cwd=ROOT,
            capture_output=True,
            text=True
        )

        if ranking_result.returncode != 0:
            raise RuntimeError(ranking_result.stderr)

    def test_pagerank_scores_sum_to_one(self):

        graph = {
            "A": ["B", "C"],
            "B": ["C"],
            "C": ["A"],
            "D": ["C"]
        }

        scores = pagerank(graph)

        self.assertAlmostEqual(
            sum(scores.values()),
            1.0,
            places=6
        )

    def test_dangling_node(self):

        graph = {
            "A": ["B"],
            "B": []
        }

        scores = pagerank(graph)

        self.assertEqual(len(scores), 2)

        self.assertAlmostEqual(
            sum(scores.values()),
            1.0,
            places=6
        )

    def test_empty_graph(self):

        scores = pagerank({})

        self.assertEqual(scores, {})

    def test_dataset_columns(self):

        df = pd.read_csv(self.dataset_path)

        required_columns = [
            "paper_id",
            "title",
            "authors",
            "publication_year",
            "citation_count",
            "doi",
            "paper_type",
            "referenced_works"
        ]

        for column in required_columns:
            self.assertIn(column, df.columns)

    def test_dataset_has_100_papers(self):

        df = pd.read_csv(self.dataset_path)

        self.assertEqual(len(df), 100)

    def test_graph_has_100_nodes(self):

        import json

        with open(self.graph_path, "r") as file:
            graph = json.load(file)

        self.assertEqual(len(graph), 100)

    def test_ranking_file_exists(self):

        self.assertTrue(self.ranking_path.exists())

    def test_ranking_has_100_papers(self):

        df = pd.read_csv(self.ranking_path)

        self.assertEqual(len(df), 100)

    def test_ranking_is_sorted(self):

        df = pd.read_csv(self.ranking_path)

        scores = df["pagerank_score"].tolist()

        self.assertEqual(
            scores,
            sorted(scores, reverse=True)
        )

    def test_ranking_has_no_missing_scores(self):

        df = pd.read_csv(self.ranking_path)

        self.assertFalse(
            df["pagerank_score"].isna().any()
        )


if __name__ == "__main__":

    print("\nRESEARCH PAPER RANKING - TESTING\n")

    unittest.main(verbosity=2)
