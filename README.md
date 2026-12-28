# Paperly — Research Paper Ranking Using PageRank

A Data Mining course project that mines citation relationships to identify influential research papers. Paperly represents publications as nodes in a directed citation graph and ranks them using an iterative PageRank implementation. A Streamlit interface supports paper exploration, score analysis and submission of an additional publication.

![Citation network](results/citation_graph.png)

## Features

- Baseline dashboard for the included 100-paper dataset, with 318 internal citation links.
- Search papers by title or author, filter by year, and download matching records.
- Explore PageRank scores, citation counts, their distribution, and the citation network.
- Rebuild the baseline graph, rankings and visualization locally.
- Look up a paper by exact title or DOI using OpenAlex and rank it in an expanded network.
- Export baseline or expanded results as CSV.

## Installation and running

Python 3.12 or 3.13 is recommended. Extract the ZIP and open a terminal **inside the project folder** (the folder containing `app.py`).

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks activation, run the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). Stop the server with Ctrl+C in the terminal.

The baseline dashboard works offline after dependencies are installed. For live lookup and expanded ranking, internet access and a working OpenAlex API connection are required. If your OpenAlex access requires an API key, set an environment variable before starting Streamlit:

```powershell
# Windows PowerShell
$env:OPENALEX_API_KEY = "your_key"
```

```bash
# macOS / Linux
export OPENALEX_API_KEY="your_key"
```

Do not commit API keys to Git.

## How to demonstrate

1. Open **Dashboard** and show the total papers, internal citation links, highest PageRank score, and top-ranked publications.
2. Open **Research Papers**. Search for a title or author, filter by publication year, and download the matching CSV.
3. Open **PageRank Analysis**. Compare citation count with PageRank and inspect the score distribution.
4. Open **Citation Network**. Explain that an edge points from the citing paper to the cited paper.
5. Open **Project Controls** and select **Rebuild Baseline Ranking** to regenerate the local outputs.
6. Open **Rank a Paper**. Enter a title or DOI (example: `10.1109/CVPR.2016.90`), confirm the result and click **Rank this paper**. Compare its rank within the expanded network. This is an online, separate workflow; the baseline data remains unchanged.

## Project structure

```text
dm project/
├── .streamlit/config.toml        # App theme
├── .gitignore                    # Ignore caches, environments and credentials
├── app.py                        # Streamlit interface and baseline pipeline
├── requirements.txt              # Python dependencies
├── testing.py                    # PageRank and bundled data/output checks
├── data/
│   └── dataset.csv               # Original 100-paper research dataset
├── src/
│   ├── preprocessing.py          # OpenAlex collection and cleaning
│   ├── openalex_client.py         # DOI/title search and metadata requests
│   ├── graph_builder.py           # Base and expanded graph functions
│   ├── pagerank.py                # From-scratch iterative PageRank
│   ├── ranking.py                 # Expanded network ranking and export
│   └── graph_visualization.py     # NetworkX/Matplotlib graph visualization
├── results/
│   ├── citation_graph.json
│   ├── citation_graph_edges.csv
│   ├── citation_graph.png
│   └── ranked_papers.csv
├── documentation/
│   ├── report.pdf
│   └── presentation.pptx
└── README.md
```

## Dataset and methodology

The included OpenAlex-derived metadata has 100 unique papers with publication years spanning 1979–2024. Each row contains:

| Field | Description |
|---|---|
| `paper_id` | Unique OpenAlex work identifier |
| `title`, `authors` | Publication title and author names |
| `publication_year` | Year of publication |
| `citation_count` | Recorded OpenAlex citation total (wider than this dataset) |
| `doi`, `paper_type` | DOI and publication category |
| `referenced_works` | Pipe-separated IDs of cited works |

The preprocessing module removes records without titles or IDs, removes duplicate IDs, normalizes missing fields and numeric values, and sorts papers by citation count. The baseline uses an induced directed graph: it retains only citation edges whose endpoints both occur in the 100-paper dataset. The expanded workflow adds a submitted OpenAlex work and available related works; additional reference-only nodes may have incomplete metadata.

### PageRank

For each node v, the implementation computes:

```text
PR(v) = (1 - d)/N + d * [ Σ PR(u)/outdegree(u) + dangling_mass/N ]
```

The sum is over papers u that cite v. N is the number of nodes, and d = 0.85. Scores start at 1/N, dangling-node score is redistributed uniformly, and the iterations stop when the L1 change falls below 1e-8 or the 100-iteration limit is reached. Higher scores indicate higher relative structural importance in the selected network.

The baseline is generated locally in `app.py` using the existing `src/pagerank.py` algorithm. The expanded workflow invokes `find_work()` and `rank_submitted_work()` from the backend, which writes separate `expanded_*.csv` and `expanded_citation_graph.json` files in `results/`.

### Baseline results

| Measure | Value |
|---|---:|
| Dataset papers | 100 |
| Internal directed citation links | 318 |
| Mean recorded citation count | 53,229.46 |
| Highest PageRank | 0.140254 |
| Total PageRank | 1.000000 |

The highest-ranked paper in the bundled baseline is *Distributed Representations of Words and Phrases and their Compositionality*. Its 39,236 recorded citations are lower than those of some other papers in the dataset, demonstrating that network position and raw citation count are different measures.

## Tests

Run the supplied tests from the project root:

```bash
python testing.py
```

These check score normalization, dangling nodes, an empty graph, dataset schema and size, graph size, and ranking completeness/sorting. The supplied test script's legacy subprocess calls do not regenerate the baseline under the current backend; use **Rebuild Baseline Ranking** in the app for actual regeneration.

The app's offline pages, literal-text search, year filter and rebuild were smoke-tested. Expanded ranking was tested with simulated OpenAlex responses; live API access depends on your connection and credentials.

## Optional: collect a fresh dataset

This will replace your current dataset if you use the same output path. Save a backup first. Baseline outputs must be rebuilt afterward.

```bash
python src/preprocessing.py --search "machine learning" --limit 100 --output data/dataset.csv
```

The supplied preprocessing script makes direct API requests; internet access and any applicable OpenAlex access requirements must be satisfied. The included dataset is sufficient for the project demonstration; recollection is optional.

## Limitations and future work

- Baseline scores describe the 100-paper sample, not global research importance or research quality.
- The dataset is collected by citation-count sorting, so it favors already highly cited papers.
- Expanded ranking is limited by API results and can include reference-only nodes. Its scores cannot be compared directly with baseline scores because the graph changes.
- The network image displays a high-degree subset of up to 30 nodes for readability; the full edge list is available as CSV.
- Potential improvements include API pagination, caching, choosing a research topic interactively, and comparing PageRank with additional centrality measures.

## Data source and algorithm

- OpenAlex: <https://openalex.org/> (publication metadata and citation relationships)
- Page, Brin, Motwani and Winograd, *The PageRank Citation Ranking: Bringing Order to the Web* (1999).
- The dataset, implementation, and outputs included in this project are the basis for the reported baseline statistics.
