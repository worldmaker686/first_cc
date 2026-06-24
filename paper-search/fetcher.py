import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

DATA_FILE = Path(__file__).with_name("data") / "papers.json"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def update_papers(config: dict) -> bool:
    """Fetch latest papers from arXiv and cache to data/papers.json."""
    category = config.get("category", "cs.AI")
    max_results = config.get("max_results", 5)

    url = (
        "http://export.arxiv.org/api/query?"
        f"search_query=cat:{category}"
        "&sortBy=submittedDate"
        "&sortOrder=descending"
        f"&max_results={max_results}"
    )

    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            xml_data = resp.read()
    except Exception as e:
        print(f"[Fetcher] Network error: {e}")
        return False

    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as e:
        print(f"[Fetcher] XML parse error: {e}")
        return False

    papers = []
    for entry in root.findall("atom:entry", ATOM_NS):
        title = entry.find("atom:title", ATOM_NS)
        summary = entry.find("atom:summary", ATOM_NS)
        published = entry.find("atom:published", ATOM_NS)
        paper_id = entry.find("atom:id", ATOM_NS)
        link = entry.find("atom:link[@rel='alternate']", ATOM_NS)

        authors = [
            name.text
            for name in entry.findall("atom:author/atom:name", ATOM_NS)
        ]

        # Clean title whitespace
        title_text = (title.text or "").replace("\n", " ").strip() if title is not None else ""

        # arXiv ID → abstract URL
        arxiv_url = (link.get("href") if link is not None else "") or (paper_id.text if paper_id is not None else "")

        papers.append(
            {
                "title": title_text,
                "authors": authors,
                "summary": (summary.text or "").strip() if summary is not None else "",
                "published": (published.text or "") if published is not None else "",
                "url": arxiv_url,
            }
        )

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": datetime.now().isoformat(),
                "papers": papers,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"[Fetcher] Saved {len(papers)} papers.")
    return True


def load_papers():
    """Load cached papers. Returns (papers list, updated_at string) or (None, None)."""
    if not DATA_FILE.exists():
        return None, None
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("papers", []), data.get("updated_at", "")
    except Exception as e:
        print(f"[Fetcher] Load error: {e}")
        return None, None
