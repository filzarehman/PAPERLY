
import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
import re
import subprocess
import sys
import html
import base64
from pathlib import Path

from src.pagerank import pagerank
from src.openalex_client import find_work
from src.ranking import rank_submitted_work

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DATASET = ROOT / "data" / "dataset.csv"
RESULTS = ROOT / "results"

if not DATASET.exists():
    DATASET = ROOT / "dataset.csv"

RANKED_FILE = RESULTS / "ranked_papers.csv"
GRAPH_FILE = RESULTS / "citation_graph.json"
GRAPH_IMAGE = RESULTS / "citation_graph.png"
EDGE_FILE = RESULTS / "citation_graph_edges.csv"

RESULTS.mkdir(exist_ok=True)

st.set_page_config(
    page_title="PAPERLY | Research Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# 2. CUSTOM DESIGN SYSTEM
# ==========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

:root {
    --ink: #242541;
    --muted: #85869F;
    --purple: #7767D9;
    --purple-dark: #5D4CC1;
    --lavender: #EEEAFE;
    --mint: #E1F5ED;
    --peach: #FDE9DF;
    --blue: #E4F0FF;
    --yellow: #FFF4D8;
    --line: #ECEBF4;
    --surface: #FFFFFF;
    --page: #F7F7FC;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: var(--page);
    color: var(--ink);
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: #292744;
    border-right: 0;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
}

[data-testid="stSidebar"] * {
    color: #F5F3FF;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #BDB9D9;
}

[data-testid="stSidebar"] hr {
    border-color: #484563;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 7px 10px;
    border-radius: 10px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #3A375B;
}

[data-testid="stSidebar"] [data-testid="stAlert"] {
    background: #3A375B;
    border: 1px solid #514D75;
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif;
    color: var(--ink);
    letter-spacing: -0.7px;
}

.main-heading {
    font-family: 'Manrope', sans-serif;
    font-size: 31px;
    font-weight: 800;
    color: var(--ink);
    letter-spacing: -1.2px;
    margin-bottom: 3px;
}

.main-subheading {
    color: var(--muted);
    font-size: 14px;
    margin-bottom: 24px;
}

.brand {
    font-family: 'Manrope', sans-serif;
    font-size: 25px;
    font-weight: 800;
    letter-spacing: -1px;
    color: white;
}

.brand-sub {
    color: #BDB9D9;
    font-size: 10px;
    letter-spacing: 2px;
    font-weight: 700;
}

.hero-card {
    position: relative;
    overflow: hidden;
    border-radius: 25px;
    padding: 34px 36px;
    background: linear-gradient(115deg, #302D55 0%, #6154A9 55%, #9588E8 100%);
    color: white;
    margin: 10px 0 25px 0;
    min-height: 230px;
}

.hero-card h1 {
    color: white;
    font-size: 31px;
    line-height: 1.2;
    font-weight: 800;
    max-width: 590px;
    margin: 0 0 12px 0;
}

.hero-card p {
    color: #E8E5FF;
    max-width: 570px;
    font-size: 14px;
    line-height: 1.7;
}

.hero-tag {
    display: inline-block;
    background: rgba(255,255,255,.15);
    color: #F1EFFF;
    padding: 6px 12px;
    border-radius: 30px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: .5px;
    margin-bottom: 18px;
}

.hero-art {
    position: absolute;
    right: 15px;
    top: 5px;
    width: 290px;
    max-width: 35%;
    opacity: .98;
}

.metric-card {
    background: white;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 19px 20px;
    min-height: 130px;
    box-shadow: 0 5px 20px rgba(43, 38, 90, .035);
}

.metric-icon {
    width: 39px;
    height: 39px;
    display: flex;
    justify-content: center;
    align-items: center;
    border-radius: 12px;
    font-size: 19px;
    margin-bottom: 12px;
}

.metric-label {
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
}

.metric-value {
    color: var(--ink);
    font-family: 'Manrope', sans-serif;
    font-size: 26px;
    font-weight: 800;
    margin-top: 4px;
}

.section-heading {
    font-family: 'Manrope', sans-serif;
    color: var(--ink);
    font-size: 20px;
    font-weight: 800;
    margin: 28px 0 12px 0;
}

.section-note {
    color: var(--muted);
    font-size: 13px;
    margin-top: -6px;
    margin-bottom: 15px;
}

.soft-card {
    background: white;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 21px;
    box-shadow: 0 5px 20px rgba(43, 38, 90, .035);
}

.feature-card {
    background: white;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 20px;
    min-height: 150px;
}

.feature-icon {
    width: 43px;
    height: 43px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 21px;
    margin-bottom: 13px;
}

.feature-title {
    font-weight: 800;
    font-size: 15px;
    color: var(--ink);
    margin-bottom: 5px;
}

.feature-text {
    font-size: 12px;
    line-height: 1.6;
    color: var(--muted);
}

.info-strip {
    border-radius: 14px;
    background: #F0EDFF;
    border: 1px solid #E5DFFF;
    color: #574B9E;
    padding: 13px 16px;
    font-size: 13px;
    line-height: 1.6;
    margin: 12px 0;
}

.success-strip {
    border-radius: 14px;
    background: #EAF8F1;
    border: 1px solid #D7F0E3;
    color: #367B5B;
    padding: 13px 16px;
    font-size: 13px;
    margin: 12px 0;
}

div.stButton > button {
    background: linear-gradient(110deg, #7666D9, #9586E9);
    color: white;
    border: 0;
    border-radius: 11px;
    padding: 10px 18px;
    font-weight: 700;
    min-height: 42px;
    transition: all .2s ease;
}

div.stButton > button:hover {
    background: #5F50BD;
    color: white;
    transform: translateY(-1px);
    border: 0;
}

div.stButton > button:focus {
    color: white;
    box-shadow: 0 0 0 3px #DED9FF;
}

div[data-testid="stDownloadButton"] button {
    border-radius: 11px;
    border: 1px solid #DCD7F5;
    color: #5F50BD;
    background: #F5F2FF;
    font-weight: 700;
}

.stTextInput input, .stSelectbox div[data-baseweb="select"],
.stTextArea textarea {
    border-radius: 11px;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--line);
    border-radius: 13px;
    overflow: hidden;
}

[data-testid="stFileUploader"] {
    background: #FBFAFF;
    border: 1px dashed #CFC7F1;
    border-radius: 15px;
    padding: 10px;
}

[data-testid="stMetric"] {
    background: white;
    border: 1px solid var(--line);
    padding: 15px;
    border-radius: 14px;
}

[data-testid="stMetricLabel"] {
    color: var(--muted);
}

[data-testid="stMetricValue"] {
    color: var(--ink);
    font-weight: 800;
}

hr {
    border-color: var(--line);
}

.footer {
    color: #9A99AD;
    font-size: 11px;
    text-align: center;
    padding: 25px 0 5px 0;
}

@media (max-width: 800px) {
    .hero-card {
        padding: 25px;
    }
    .hero-art {
        opacity: .18;
        max-width: 60%;
    }
    .hero-card h1 {
        font-size: 25px;
    }
}
</style>
""", unsafe_allow_html=True)


# ==========================================================
# 3. BUILT-IN ORIGINAL VECTOR ILLUSTRATIONS
# ==========================================================

def illustration(kind="research"):
    """Return a self-contained pastel SVG illustration."""

    drawings = {
        "research": """
        <svg viewBox="0 0 340 250" xmlns="http://www.w3.org/2000/svg">
          <ellipse cx="175" cy="218" rx="125" ry="15" fill="#29244E" opacity=".16"/>
          <circle cx="245" cy="67" r="43" fill="#C8BFFF" opacity=".35"/>
          <circle cx="75" cy="65" r="27" fill="#B8F0DD" opacity=".8"/>
          <rect x="83" y="63" width="145" height="142" rx="12" fill="#F8F6FF" transform="rotate(-7 83 63)"/>
          <rect x="103" y="45" width="145" height="155" rx="12" fill="#FFFFFF" stroke="#E6E0FF" stroke-width="3" transform="rotate(5 103 45)"/>
          <rect x="125" y="73" width="90" height="9" rx="4" fill="#A89AEF"/>
          <rect x="125" y="92" width="99" height="5" rx="2" fill="#DDD8F7"/>
          <rect x="125" y="105" width="85" height="5" rx="2" fill="#DDD8F7"/>
          <rect x="125" y="118" width="96" height="5" rx="2" fill="#DDD8F7"/>
          <rect x="125" y="143" width="39" height="34" rx="6" fill="#D9F4E9"/>
          <path d="M132 165 L143 153 L151 160 L160 148" fill="none" stroke="#68B99B" stroke-width="4" stroke-linecap="round"/>
          <circle cx="251" cy="154" r="34" fill="#FFE4D8"/>
          <circle cx="251" cy="154" r="21" fill="none" stroke="#A58DE8" stroke-width="7"/>
          <path d="M267 170 L286 190" stroke="#A58DE8" stroke-width="9" stroke-linecap="round"/>
          <circle cx="65" cy="151" r="8" fill="#F5C8B7"/>
          <path d="M48 185 Q65 159 82 185" fill="#A9E4D0"/>
          <path d="M34 188 Q65 178 95 188" fill="none" stroke="#A9E4D0" stroke-width="5" stroke-linecap="round"/>
          <path d="M274 42 L281 29 L288 42 L301 49 L288 56 L281 69 L274 56 L261 49Z" fill="#FFE6A9"/>
        </svg>
        """,
        "network": """
        <svg viewBox="0 0 340 250" xmlns="http://www.w3.org/2000/svg">
          <circle cx="165" cy="120" r="95" fill="#F0EDFF"/>
          <g stroke="#A69AE8" stroke-width="4" opacity=".8">
            <path d="M165 120 L70 65 L75 180 L165 120 L260 63 L270 180 L165 120 L165 28 L165 215"/>
            <path d="M70 65 L165 28 L260 63 M75 180 L165 215 L270 180"/>
          </g>
          <g fill="#B7EBD8" stroke="#FFFFFF" stroke-width="5">
            <circle cx="70" cy="65" r="18"/><circle cx="75" cy="180" r="18"/>
            <circle cx="165" cy="28" r="18"/><circle cx="165" cy="215" r="18"/>
            <circle cx="260" cy="63" r="18"/><circle cx="270" cy="180" r="18"/>
          </g>
          <circle cx="165" cy="120" r="29" fill="#8879E4" stroke="#FFFFFF" stroke-width="7"/>
          <circle cx="165" cy="120" r="10" fill="#FFFFFF"/>
          <circle cx="45" cy="124" r="7" fill="#F8C9B9"/>
          <circle cx="295" cy="115" r="8" fill="#F8C9B9"/>
          <path d="M42 35 L49 21 L56 35 L70 42 L56 49 L49 63 L42 49 L28 42Z" fill="#FFE4A4"/>
        </svg>
        """,
        "upload": """
        <svg viewBox="0 0 340 250" xmlns="http://www.w3.org/2000/svg">
          <ellipse cx="170" cy="220" rx="105" ry="13" fill="#39315C" opacity=".12"/>
          <rect x="90" y="62" width="160" height="145" rx="16" fill="#E6E0FF"/>
          <rect x="105" y="46" width="130" height="157" rx="13" fill="#FFFFFF" stroke="#D9D0FF" stroke-width="3"/>
          <path d="M130 85 H209 M130 103 H209 M130 121 H195" stroke="#D4CEF0" stroke-width="7" stroke-linecap="round"/>
          <rect x="132" y="145" width="76" height="33" rx="9" fill="#DDF5EB"/>
          <path d="M170 167 V130 M155 145 L170 130 L185 145" fill="none" stroke="#62B99A" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="250" cy="70" r="31" fill="#FFE6DA"/>
          <path d="M235 70 L247 82 L268 57" fill="none" stroke="#C48A74" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="78" cy="156" r="18" fill="#C5EEDF"/>
          <path d="M78 146 V166 M69 155 L78 146 L87 155" stroke="#5EAA8D" stroke-width="4" fill="none" stroke-linecap="round"/>
          <path d="M280 150 L286 137 L293 150 L306 157 L293 164 L286 177 L280 164 L267 157Z" fill="#FFE4A4"/>
        </svg>
        """
    }

    return drawings.get(kind, drawings["research"])


# ==========================================================
# 4. HELPER FUNCTIONS
# ==========================================================

def safe_text(value, fallback="Unknown"):
    if pd.isna(value) or str(value).strip() in ("", "nan", "None"):
        return fallback
    return str(value).strip()


def load_dataset():
    if not DATASET.exists():
        return pd.DataFrame()
    return pd.read_csv(DATASET)


def load_rankings():
    if not RANKED_FILE.exists():
        return pd.DataFrame()
    return pd.read_csv(RANKED_FILE)


def load_edges():
    if not EDGE_FILE.exists():
        return pd.DataFrame()
    return pd.read_csv(EDGE_FILE)


def metric_card(label, value, icon, color):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon" style="background:{color};">{icon}</div>
        <div class="metric-label">{html.escape(str(label))}</div>
        <div class="metric-value">{html.escape(str(value))}</div>
    </div>
    """, unsafe_allow_html=True)


def feature_card(icon, title, description, color):
    st.markdown(f"""
    <div class="feature-card">
        <div class="feature-icon" style="background:{color};">{icon}</div>
        <div class="feature-title">{html.escape(title)}</div>
        <div class="feature-text">{html.escape(description)}</div>
    </div>
    """, unsafe_allow_html=True)


def page_header(title, subtitle):
    st.markdown(
        f'<div class="main-heading">{html.escape(title)}</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        f'<div class="main-subheading">{html.escape(subtitle)}</div>',
        unsafe_allow_html=True
    )


def rebuild_baseline(dataset):
    """Build the original dataset-only graph and ranking."""

    papers = dataset.dropna(subset=["paper_id"]).copy()
    papers["paper_id"] = papers["paper_id"].astype(str).str.strip()
    papers = papers[papers["paper_id"] != ""]
    papers = papers.drop_duplicates("paper_id")

    if papers.empty:
        raise ValueError("The dataset contains no valid paper IDs.")

    ids = set(papers["paper_id"])

    graph = {}

    for row in papers.itertuples(index=False):
        references = str(row.referenced_works)
        links = [
            part.strip()
            for part in references.split("|")
            if part.strip() and part.strip() in ids
        ]
        graph[row.paper_id] = list(dict.fromkeys(links))

    scores = pagerank(graph)

    ranked = papers.copy()
    ranked["pagerank_score"] = ranked["paper_id"].map(scores)
    ranked = ranked.sort_values(
        ["pagerank_score", "paper_id"],
        ascending=[False, True]
    ).reset_index(drop=True)

    ranked.insert(0, "rank", range(1, len(ranked) + 1))

    edge_rows = [
        (source, target)
        for source, targets in graph.items()
        for target in targets
    ]

    edges = pd.DataFrame(edge_rows, columns=["source", "target"])

    RESULTS.mkdir(exist_ok=True)
    GRAPH_FILE.write_text(json.dumps(graph, indent=4), encoding="utf-8")
    ranked.to_csv(RANKED_FILE, index=False)
    edges.to_csv(EDGE_FILE, index=False)

    return ranked, edges


def rebuild_visualization():
    """Run the existing graph visualization script."""

    script = SRC / "graph_visualization.py"

    if not script.exists():
        raise FileNotFoundError("src/graph_visualization.py was not found.")

    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT,
        env={**os.environ, "MPLBACKEND": "Agg"},
        capture_output=True,
        text=True,
        timeout=90
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr[-1500:] if result.stderr else
            "The graph image could not be generated."
        )

    if not GRAPH_IMAGE.exists():
        raise RuntimeError("No graph image was generated.")


def extract_pdf_details(uploaded_file):
    """Extract searchable text and attempt to identify DOI/title."""

    if PdfReader is None:
        raise ImportError("Install pypdf to use PDF uploads: pip install pypdf")

    reader = PdfReader(uploaded_file)
    text_parts = []

    for page in reader.pages[:5]:
        text_parts.append(page.extract_text() or "")

    full_text = "\n".join(text_parts)

    doi_match = re.search(
        r'\b10\.\d{4,9}/[-._;()/:A-Z0-9]+',
        full_text,
        flags=re.I
    )

    doi = doi_match.group(0).rstrip(".,;:)") if doi_match else ""

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in full_text.splitlines()
    ]
    lines = [
        line for line in lines
        if len(line) > 18 and not line.lower().startswith(
            ("abstract", "keywords", "copyright", "received", "published")
        )
    ]

    title = lines[0] if lines else ""

    # A DOI is a stronger identifier than a guessed title.
    return {
        "title": title[:250],
        "doi": doi,
        "text": full_text
    }


def lookup_openalex(query):
    """Look up a work while keeping API errors readable."""

    if not query or not query.strip():
        raise ValueError("Enter a paper title or DOI.")

    return find_work(query.strip())


def run_paper_ranking(candidate):
    """Run the expanded-network ranking for a confirmed OpenAlex work."""

    result, expanded = rank_submitted_work(candidate)

    st.session_state["submitted_result"] = result
    st.session_state["expanded_rankings"] = expanded
    st.session_state["ranked_candidate_id"] = candidate.get("id")


def display_expanded_result():
    result = st.session_state.get("submitted_result")
    expanded = st.session_state.get("expanded_rankings")

    if result is None or expanded is None:
        return

    st.markdown('<div class="section-heading">Ranking results</div>',
                unsafe_allow_html=True)

    st.markdown(
        '<div class="success-strip">✓ Expanded citation network ranking completed.</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3)

    with a:
        st.metric(
            "Paper position",
            f"{int(result['rank']):,} / {len(expanded):,}"
        )

    with b:
        st.metric(
            "PageRank score",
            f"{float(result['pagerank_score']):.8f}"
        )

    with c:
        citations = pd.to_numeric(
            result.get("citation_count"),
            errors="coerce"
        )
        st.metric(
            "Recorded citations",
            f"{int(citations):,}" if pd.notna(citations) else "Unknown"
        )

    st.markdown(f"""
    <div class="soft-card">
        <div style="font-size:11px;color:#8A89A1;font-weight:700;letter-spacing:1px;">
            ANALYZED PUBLICATION
        </div>
        <div style="font-family:Manrope;font-size:19px;font-weight:800;margin:8px 0;color:#292744;">
            {html.escape(safe_text(result.get("title"), "Untitled publication"))}
        </div>
        <div style="font-size:12px;color:#85869F;">
            {html.escape(safe_text(result.get("authors")))}
        </div>
        <div style="font-size:12px;color:#85869F;margin-top:5px;">
            Publication year: {html.escape(safe_text(result.get("publication_year")))}
        </div>
        <div style="font-size:12px;color:#85869F;margin-top:5px;">
            DOI: {html.escape(safe_text(result.get("doi"), "Not available"))}
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="info-strip">
        This rank is relative to the expanded citation network retrieved for this analysis.
        OpenAlex coverage can be incomplete, and this score is not a universal measure
        of academic quality.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("#### Top papers in the expanded network")

    display_columns = [
        col for col in [
            "rank", "title", "paper_id",
            "citation_count", "pagerank_score"
        ]
        if col in expanded.columns
    ]

    st.dataframe(
        expanded[display_columns].head(20),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "↓ Download expanded ranking CSV",
        data=expanded.to_csv(index=False).encode("utf-8"),
        file_name="expanded_ranked_papers.csv",
        mime="text/csv",
        key="download_expanded"
    )


# ==========================================================
# 5. SIDEBAR NAVIGATION
# ==========================================================

with st.sidebar:

    st.markdown('<div class="brand">✦ PAPERLY</div>',
                unsafe_allow_html=True)
    st.markdown(
        '<div class="brand-sub">RESEARCH INTELLIGENCE</div>',
        unsafe_allow_html=True
    )

    st.markdown("---")

    st.markdown("**WORKSPACE**")

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Research Papers",
            "Rank a Paper",
            "PageRank Analysis",
            "Citation Network",
            "About Project"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    st.markdown("**ANALYSIS ENGINE**")
    st.info("PageRank algorithm\n\nDamping factor: 0.85")

    st.markdown("---")

    st.markdown("**DATA SOURCES**")
    st.caption("• Project research dataset")
    st.caption("• OpenAlex Works API")

    st.markdown("---")
    st.caption("PAPERLY · Research Paper Ranking")
    st.caption("Academic project workspace")


# ==========================================================
# 6. LOAD PROJECT DATA
# ==========================================================

try:
    dataset = load_dataset()
    rankings = load_rankings()
    edges = load_edges()

except (OSError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"Could not read project data: {exc}")
    st.stop()


required_dataset = {
    "paper_id", "title", "authors",
    "publication_year", "citation_count",
    "referenced_works"
}

required_rankings = {
    "rank", "title", "authors",
    "publication_year", "citation_count",
    "pagerank_score"
}

if dataset.empty or not required_dataset.issubset(dataset.columns):
    st.error(
        "A valid dataset is required. Check that data/dataset.csv exists "
        "and contains the required columns."
    )
    st.stop()

if not rankings.empty and not required_rankings.issubset(rankings.columns):
    st.warning("The saved ranking file is incomplete. Rebuild the baseline ranking.")
    rankings = pd.DataFrame()


# ==========================================================
# 7. GLOBAL HEADER AND PROJECT CONTROLS
# ==========================================================

page_header(
    "Research Intelligence",
    "Your workspace for exploring academic research and citation influence."
)

with st.expander("⚙️ Project controls"):

    st.write(
        "Rebuild the original dataset-only citation graph and baseline ranking. "
        "This operation does not modify your original dataset."
    )

    if st.button("Rebuild baseline ranking", key="rebuild_baseline"):

        try:
            with st.spinner("Rebuilding the baseline citation graph..."):
                rankings, edges = rebuild_baseline(dataset)

            st.success(
                f"Completed: {len(rankings)} papers and {len(edges)} citation links."
            )

            GRAPH_IMAGE.unlink(missing_ok=True)

            if not edges.empty:
                with st.spinner("Generating the citation visualization..."):
                    rebuild_visualization()
                st.success("Citation network visualization updated.")
            else:
                st.info("No internal citation links were found.")

        except Exception as exc:
            st.error(f"Baseline rebuild failed: {exc}")


# ==========================================================
# 8. DASHBOARD
# ==========================================================

if page == "Dashboard":

    hero_art = illustration("research")

    st.markdown(f"""
    <div class="hero-card">
        <div class="hero-tag">✦ YOUR RESEARCH WORKSPACE</div>
        <h1>Make research discovery more intelligent.</h1>
        <p>
            Explore academic publications, understand citation relationships
            and identify influential research using graph theory and PageRank.
        </p>
        <div class="hero-art">{hero_art}</div>
    </div>
    """, unsafe_allow_html=True)

    if rankings.empty:
        st.warning(
            "Baseline rankings are not available yet. Open Project Controls "
            "and select Rebuild baseline ranking."
        )
        st.stop()

    total_papers = len(dataset)
    total_edges = len(edges)

    avg_citations = pd.to_numeric(
        dataset["citation_count"], errors="coerce"
    ).mean()

    highest_score = pd.to_numeric(
        rankings["pagerank_score"], errors="coerce"
    ).max()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card("Research papers", f"{total_papers:,}", "📚", "#EEEAFE")

    with c2:
        metric_card("Citation links", f"{total_edges:,}", "↗", "#DDF5EC")

    with c3:
        metric_card(
            "Average citations",
            f"{avg_citations:,.0f}" if pd.notna(avg_citations) else "N/A",
            "📈",
            "#FDE9DF"
        )

    with c4:
        metric_card(
            "Highest PageRank",
            f"{highest_score:.4f}" if pd.notna(highest_score) else "N/A",
            "✦",
            "#E4F0FF"
        )

    st.markdown(
        '<div class="section-heading">Your research overview</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="section-note">A quick view of the most influential papers in your baseline dataset.</div>',
        unsafe_allow_html=True
    )

    left, right = st.columns([1.45, 1])

    with left:
        top10 = rankings.head(10).copy()

        top10["chart_title"] = top10["title"].astype(str).map(
            lambda value: value if len(value) <= 42 else value[:39] + "..."
        )

        fig = px.bar(
            top10.sort_values("pagerank_score"),
            x="pagerank_score",
            y="chart_title",
            hover_name="title",
            orientation="h",
            color="pagerank_score",
            color_continuous_scale=["#D8D1FA", "#7666D9"],
            labels={
                "pagerank_score": "PageRank score",
                "chart_title": "Research paper"
            }
        )

        fig.update_layout(
            template="plotly_white",
            height=430,
            showlegend=False,
            coloraxis_showscale=False,
            margin=dict(l=5, r=10, t=15, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans", color="#666681")
        )

        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("""
        <div class="soft-card" style="height:100%;">
            <div style="font-size:11px;color:#8A89A1;font-weight:700;letter-spacing:1px;">
                HOW PAPERLY WORKS
            </div>
            <div style="font-family:Manrope;font-size:20px;font-weight:800;margin:12px 0;">
                From papers to insights
            </div>
            <div style="font-size:13px;color:#85869F;line-height:1.8;">
                01 &nbsp; Collect research paper metadata<br>
                02 &nbsp; Prepare citation relationships<br>
                03 &nbsp; Build a directed citation graph<br>
                04 &nbsp; Calculate PageRank scores<br>
                05 &nbsp; Explore influential publications
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="soft-card">
            <div style="font-size:12px;color:#85869F;">NETWORK SNAPSHOT</div>
            <div style="font-size:25px;font-weight:800;color:#5F50BD;margin:8px 0;">
                {total_papers:,} papers
            </div>
            <div style="font-size:12px;color:#85869F;">
                {total_edges:,} internal citation relationships
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">Top 5 research papers</div>',
        unsafe_allow_html=True
    )

    st.dataframe(
        rankings.head(5)[
            ["rank", "title", "citation_count", "pagerank_score"]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.markdown(
        '<div class="section-heading">Explore PAPERLY</div>',
        unsafe_allow_html=True
    )

    f1, f2, f3 = st.columns(3)

    with f1:
        feature_card(
            "🔎", "Research explorer",
            "Search, filter and inspect papers in your original dataset.",
            "#EEEAFE"
        )

    with f2:
        feature_card(
            "🧠", "Paper ranking",
            "Look up a publication through OpenAlex and calculate its expanded-network rank.",
            "#DDF5EC"
        )

    with f3:
        feature_card(
            "🕸️", "Citation analysis",
            "Explore graph relationships and understand PageRank results.",
            "#FDE9DF"
        )


# ==========================================================
# 9. RESEARCH PAPERS
# ==========================================================

elif page == "Research Papers":

    page_header(
        "Research Paper Explorer",
        "Search and explore the publications included in your original dataset."
    )

    if rankings.empty:
        st.warning("Build the baseline ranking first using Project Controls.")
        st.stop()

    st.markdown('<div class="soft-card">', unsafe_allow_html=True)

    search = st.text_input(
        "Search by title or author",
        placeholder="Type a paper title or author name..."
    )

    filtered = rankings.copy()

    if search:
        title_match = filtered["title"].astype(str).str.contains(
            search, case=False, na=False, regex=False
        )
        author_match = filtered["authors"].astype(str).str.contains(
            search, case=False, na=False, regex=False
        )
        filtered = filtered[title_match | author_match]

    if "publication_year" in filtered.columns:

        years = sorted(
            pd.to_numeric(
                filtered["publication_year"], errors="coerce"
            ).dropna().astype(int).unique(),
            reverse=True
        )

        if years:
            selected_year = st.selectbox(
                "Publication year",
                ["All years"] + [str(year) for year in years]
            )

            if selected_year != "All years":
                filtered = filtered[
                    pd.to_numeric(
                        filtered["publication_year"], errors="coerce"
                    ) == int(selected_year)
                ]

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        f'<div class="section-heading">{len(filtered):,} papers found</div>',
        unsafe_allow_html=True
    )

    display_columns = [
        col for col in [
            "rank", "title", "authors", "publication_year",
            "citation_count", "pagerank_score"
        ]
        if col in filtered.columns
    ]

    st.dataframe(
        filtered[display_columns],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "↓ Download search results",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="filtered_ranked_papers.csv",
        mime="text/csv"
    )


# ==========================================================
# 10. RANK A PAPER - OPENALEX AND PDF
# ==========================================================

elif page == "Rank a Paper":

    page_header(
        "Rank a Research Paper",
        "Analyze a publication using OpenAlex and an expanded citation network."
    )

    st.markdown(f"""
    <div class="soft-card" style="margin-bottom:20px;">
        <div style="display:flex;align-items:center;gap:20px;flex-wrap:wrap;">
            <div style="width:145px;max-width:35%;">{illustration("upload")}</div>
            <div style="flex:1;min-width:200px;">
                <div style="font-family:Manrope;font-size:19px;font-weight:800;">
                    Discover a paper beyond your dataset
                </div>
                <div style="font-size:13px;color:#85869F;line-height:1.7;margin-top:7px;">
                    Search with a DOI or title, or upload a text-based PDF.
                    PAPERLY retrieves the publication from OpenAlex and calculates
                    its position in an expanded citation network.
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Option 1 · Search by title or DOI")

    with st.form("paper_lookup_form"):
        query = st.text_input(
            "Paper title or DOI",
            placeholder="Example: 10.1109/CVPR.2016.90"
        )
        lookup_button = st.form_submit_button(
            "Find publication",
            use_container_width=True
        )

    if lookup_button:

        st.session_state.pop("candidate", None)
        st.session_state.pop("submitted_result", None)
        st.session_state.pop("expanded_rankings", None)

        if not query.strip():
            st.warning("Enter a paper title or DOI.")
        else:
            try:
                with st.spinner("Searching OpenAlex..."):
                    candidate = lookup_openalex(query)

                if candidate:
                    st.session_state["candidate"] = candidate
                else:
                    st.warning(
                        "No confident match found. Try the exact DOI or title."
                    )

            except Exception as exc:
                st.error(f"OpenAlex lookup failed: {exc}")

    st.markdown("---")
    st.markdown("### Option 2 · Upload a research paper PDF")

    uploaded_pdf = st.file_uploader(
        "Upload a text-based research paper",
        type=["pdf"],
        help="Scanned PDFs require OCR and are not supported by this text extraction workflow."
    )

    if uploaded_pdf is not None:

        st.caption(
            f"Selected file: {uploaded_pdf.name} · "
            f"{uploaded_pdf.size / 1024:.1f} KB"
        )

        if st.button("Extract paper details", use_container_width=True):

            try:
                with st.spinner("Reading PDF text..."):
                    pdf_details = extract_pdf_details(uploaded_pdf)

                st.session_state["pdf_details"] = pdf_details

                if pdf_details["doi"]:
                    st.success(f"DOI found: {pdf_details['doi']}")
                else:
                    st.info(
                        "No DOI was detected. Check the extracted title before searching."
                    )

                st.text_input(
                    "Extracted title",
                    value=pdf_details["title"],
                    key="pdf_title_preview",
                    disabled=True
                )

            except Exception as exc:
                st.error(f"Could not extract PDF text: {exc}")

    pdf_details = st.session_state.get("pdf_details")

    if pdf_details:

        pdf_query = pdf_details.get("doi") or pdf_details.get("title", "")

        if st.button(
            "Find uploaded paper in OpenAlex",
            use_container_width=True,
            key="find_pdf_work"
        ):

            if not pdf_query.strip():
                st.warning("The PDF did not contain a usable DOI or title.")
            else:
                try:
                    with st.spinner("Matching the PDF to OpenAlex..."):
                        candidate = lookup_openalex(pdf_query)

                    if candidate:
                        st.session_state["candidate"] = candidate
                        st.session_state.pop("submitted_result", None)
                        st.session_state.pop("expanded_rankings", None)
                    else:
                        st.warning(
                            "No confident OpenAlex match was found. "
                            "Try searching manually by title or DOI."
                        )

                except Exception as exc:
                    st.error(f"OpenAlex lookup failed: {exc}")

    # Display the matched work
    candidate = st.session_state.get("candidate")

    if candidate:

        st.markdown("---")
        st.markdown("### Matched publication")

        st.markdown(f"""
        <div class="soft-card">
            <div style="font-size:18px;font-weight:800;color:#292744;">
                {html.escape(safe_text(candidate.get("title"), "Untitled"))}
            </div>
            <div style="font-size:12px;color:#85869F;margin-top:9px;">
                Year: {html.escape(safe_text(candidate.get("publication_year")))}
            </div>
            <div style="font-size:12px;color:#85869F;margin-top:5px;">
                DOI: {html.escape(safe_text(candidate.get("doi"), "Not available"))}
            </div>
            <div style="font-size:11px;color:#85869F;margin-top:5px;">
                OpenAlex ID: {html.escape(safe_text(candidate.get("id")))}
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "✦ Rank this paper",
            type="primary",
            use_container_width=True
        ):

            st.session_state.pop("submitted_result", None)
            st.session_state.pop("expanded_rankings", None)

            try:
                with st.spinner(
                    "Retrieving citation relationships and calculating PageRank..."
                ):
                    run_paper_ranking(candidate)

            except Exception as exc:
                st.error(f"Expanded ranking failed: {exc}")

    display_expanded_result()


# ==========================================================
# 11. PAGERANK ANALYSIS
# ==========================================================

elif page == "PageRank Analysis":

    page_header(
        "PageRank Analysis",
        "Understand how citation relationships influence research-paper importance."
    )

    if rankings.empty:
        st.warning("Build the baseline ranking first.")
        st.stop()

    st.markdown("""
    <div class="info-strip">
        Baseline PageRank uses directed citation links between papers in the
        included dataset. It is a network-based importance score, not a direct
        measure of research quality.
    </div>
    """, unsafe_allow_html=True)

    top = rankings.head(20).copy()

    top["citation_count"] = pd.to_numeric(
        top["citation_count"], errors="coerce"
    ).fillna(0)

    top["pagerank_score"] = pd.to_numeric(
        top["pagerank_score"], errors="coerce"
    ).fillna(0)

    st.markdown("### Citation count vs PageRank")

    fig = px.scatter(
        top,
        x="citation_count",
        y="pagerank_score",
        size="pagerank_score",
        color="pagerank_score",
        hover_name="title",
        color_continuous_scale=["#DAD4FA", "#7666D9"],
        labels={
            "citation_count": "Citation count",
            "pagerank_score": "PageRank score"
        }
    )

    fig.update_layout(
        template="plotly_white",
        height=460,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#666681")
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### PageRank score distribution")

    histogram = px.histogram(
        rankings,
        x="pagerank_score",
        nbins=20,
        color_discrete_sequence=["#8878E3"]
    )

    histogram.update_layout(
        template="plotly_white",
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#666681")
    )

    st.plotly_chart(histogram, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Total PageRank score",
            f"{rankings['pagerank_score'].sum():.6f}"
        )

    with col2:
        st.metric("Ranked publications", f"{len(rankings):,}")


# ==========================================================
# 12. CITATION NETWORK
# ==========================================================

elif page == "Citation Network":

    page_header(
        "Citation Network",
        "Explore the directed relationships between research publications."
    )

    st.markdown(f"""
    <div class="soft-card" style="margin-bottom:18px;">
        <div style="display:flex;gap:20px;align-items:center;flex-wrap:wrap;">
            <div style="width:155px;max-width:35%;">{illustration("network")}</div>
            <div style="flex:1;min-width:190px;">
                <div style="font-family:Manrope;font-size:19px;font-weight:800;">
                    See how research connects
                </div>
                <div style="font-size:13px;color:#85869F;line-height:1.7;margin-top:7px;">
                    Each node represents a publication. A directed edge points
                    from the citing paper to the paper it references.
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if GRAPH_IMAGE.exists():

        st.image(
            str(GRAPH_IMAGE),
            caption="Baseline research-paper citation network",
            use_container_width=True
        )

    else:

        st.warning(
            "Citation graph image not found. Open Project Controls and "
            "rebuild the baseline ranking to generate it."
        )

    if not edges.empty:

        st.markdown("### Citation relationships")

        st.dataframe(
            edges,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "↓ Download citation edges",
            data=edges.to_csv(index=False).encode("utf-8"),
            file_name="citation_graph_edges.csv",
            mime="text/csv"
        )

    else:
        st.info("No citation-edge data is currently available.")


# ==========================================================
# 13. ABOUT PROJECT
# ==========================================================

elif page == "About Project":

    page_header(
        "About PAPERLY",
        "The technology and methodology behind this research intelligence system."
    )

    st.markdown(f"""
    <div class="hero-card">
        <div class="hero-tag">ABOUT THE PROJECT</div>
        <h1>Research connections. Meaningful insights.</h1>
        <p>
            PAPERLY applies graph theory and the PageRank algorithm
            to explore academic citation networks and rank research papers.
        </p>
        <div class="hero-art">{illustration("network")}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Project overview")

    st.write(
        "PAPERLY is a research paper ranking system. It models publications "
        "as nodes in a directed graph and citation relationships as directed edges. "
        "The PageRank algorithm then estimates the relative importance of each "
        "paper within that graph."
    )

    st.markdown("### Technologies used")

    t1, t2, t3 = st.columns(3)

    with t1:
        feature_card("🐍", "Python", "Core programming language.", "#EEEAFE")

    with t2:
        feature_card("📊", "Pandas & Plotly", "Data processing and interactive analytics.", "#DDF5EC")

    with t3:
        feature_card("🌐", "OpenAlex", "External academic metadata and citation lookup.", "#E4F0FF")

    st.markdown("### Project workflow")

    workflow = [
        ("01", "Data collection", "Load the original research-paper dataset."),
        ("02", "Preprocessing", "Clean metadata and reference information."),
        ("03", "Graph construction", "Represent papers and citations as a directed graph."),
        ("04", "PageRank", "Calculate network-based importance scores."),
        ("05", "Ranking", "Sort papers by their PageRank scores."),
        ("06", "Visualization", "Explore the citation network and analytical results."),
        ("07", "External lookup", "Retrieve additional publications through OpenAlex.")
    ]

    for number, title, description in workflow:
        st.markdown(f"""
        <div style="display:flex;gap:15px;padding:13px 5px;border-bottom:1px solid #ECEBF4;">
            <div style="background:#EEEAFE;color:#6556C4;border-radius:10px;
                        min-width:38px;height:38px;display:flex;align-items:center;
                        justify-content:center;font-weight:800;font-size:12px;">
                {number}
            </div>
            <div>
                <div style="font-weight:800;color:#292744;">{title}</div>
                <div style="font-size:12px;color:#85869F;margin-top:4px;">
                    {description}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### Understanding the rankings")

    st.markdown("""
    - **Baseline ranking:** Uses citation links between papers in the original dataset.
    - **Expanded ranking:** Adds a submitted OpenAlex publication and retrieved external citation relationships.
    - **PageRank score:** Measures relative network importance, not research quality.
    - **Coverage limitation:** OpenAlex may not contain every paper or citation.
    - **PDF limitation:** The upload workflow extracts text from text-based PDFs; scanned documents need OCR.
    """)


# ==========================================================
# 14. FOOTER
# ==========================================================

st.markdown("""
<div class="footer">
    PAPERLY · Research Intelligence Workspace<br>
    Built with Python, Streamlit, Plotly and the PageRank algorithm
</div>
""", unsafe_allow_html=True)
