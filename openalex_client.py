
import os
import re
import requests
from difflib import SequenceMatcher

BASE_URL = "https://api.openalex.org"
TIMEOUT = 30

API_KEY = os.getenv("OPENALEX_API_KEY")


def clean_doi(doi):
    doi = str(doi).strip()
    doi = re.sub(r"^https?://doi\.org/", "", doi, flags=re.I)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.I)
    return doi.rstrip(".,; ")


def normalize_title(title):
    title = str(title).lower()
    return re.sub(r"[^a-z0-9]+", " ", title).strip()


def api_request(endpoint, params=None):
    params = params or {}

    if API_KEY:
        params["api_key"] = API_KEY

    response = requests.get(
        f"{BASE_URL}/{endpoint.lstrip('/')}",
        params=params,
        timeout=TIMEOUT
    )

    response.raise_for_status()
    return response.json()


def find_work(query):
    """
    Find a research paper by DOI or title.
    Returns an OpenAlex work object or None.
    """

    query = str(query).strip()

    if not query:
        return None

    # DOI lookup
    if re.search(r"10\.\d{4,9}/", query, re.I):
        doi = clean_doi(query)

        data = api_request(
            "works",
            {
                "filter": f"doi:https://doi.org/{doi}",
                "per_page": 1
            }
        )

        results = data.get("results", [])

        if results:
            return results[0]

        return None

    # Title lookup
    data = api_request(
        "works",
        {
            "search": query,
            "per_page": 10
        }
    )

    results = data.get("results", [])

    if not results:
        return None

    target = normalize_title(query)

    best_work = None
    best_score = 0

    for work in results:
        title = work.get("title") or ""
        score = SequenceMatcher(
            None,
            target,
            normalize_title(title)
        ).ratio()

        if score > best_score:
            best_score = score
            best_work = work

    # Avoid accepting an unrelated search result
    if best_score >= 0.80:
        return best_work

    return None


def get_works_by_ids(work_ids):
    """
    Retrieve multiple OpenAlex works in one request.
    """

    ids = []

    for work_id in work_ids:
        short_id = str(work_id).rstrip("/").split("/")[-1]

        if re.fullmatch(r"W\d+", short_id):
            ids.append(short_id)

    ids = list(dict.fromkeys(ids))[:100]

    if not ids:
        return []

    data = api_request(
        "works",
        {
            "filter": "openalex:" + "|".join(ids),
            "per_page": 100
        }
    )

    return data.get("results", [])


def get_citing_works(openalex_id, limit=100):
    """
    Retrieve papers that cite the submitted paper.
    """

    short_id = str(openalex_id).rstrip("/").split("/")[-1]

    data = api_request(
        "works",
        {
            "filter": f"cites:{short_id}",
            "per_page": min(limit, 100)
        }
    )

    return data.get("results", [])


def get_work_metadata(work):
    return {
        "paper_id": work.get("id", ""),
        "title": work.get("title", "Unknown title"),
        "doi": work.get("doi", ""),
        "authors": ", ".join(
            author.get("author", {}).get("display_name", "")
            for author in work.get("authorships", [])
        ),
        "publication_year": work.get("publication_year"),
        "citation_count": work.get("cited_by_count", 0),
        "referenced_works": work.get("referenced_works", [])
    }
