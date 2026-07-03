import re
import urllib.request
from pathlib import Path


def extract_links_from_text(text: str) -> dict[str, str]:
    """Scan text for common paper-related links."""
    links = {
        "pdf": "",
        "code": "",
        "project": "",
        "other": [],
    }

    if not text:
        return links

    # GitHub / GitLab / Bitbucket
    code_pattern = re.compile(
        r"https?://(?:github\.com|gitlab\.com|bitbucket\.org)/[\w\-._]+/[\w\-._]+/?[\w\-._/]*",
        re.IGNORECASE,
    )
    for m in code_pattern.finditer(text):
        url = m.group(0)
        if url not in links["other"]:
            links["other"].append(url)
        if not links["code"]:
            links["code"] = url

    # Project page (common keywords)
    project_pattern = re.compile(
        r"https?://[\w\-._/]*(?:project|homepage|website|demo)[\w\-._/]*",
        re.IGNORECASE,
    )
    for m in project_pattern.finditer(text):
        url = m.group(0)
        if url not in links["other"]:
            links["other"].append(url)
        if not links["project"]:
            links["project"] = url

    # Generic arXiv PDF link
    pdf_pattern = re.compile(r"https?://arxiv\.org/pdf/\d{4}\.\d+", re.IGNORECASE)
    for m in pdf_pattern.finditer(text):
        if not links["pdf"]:
            links["pdf"] = m.group(0)

    return links


def arxiv_id_from_url(url: str) -> str:
    """Extract arXiv ID from abstract or PDF URL."""
    m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d+(?:v\d+)?)", url, re.IGNORECASE)
    if m:
        return m.group(1)
    m = re.search(r"(\d{4}\.\d+)(?:v\d+)?$", url)
    if m:
        return m.group(1)
    return ""


def build_arxiv_links(url: str) -> dict[str, str]:
    """Given an arXiv abstract URL, build Abs + PDF links."""
    arxiv_id = arxiv_id_from_url(url)
    if not arxiv_id:
        return {"abs": url, "pdf": ""}
    return {
        "abs": f"https://arxiv.org/abs/{arxiv_id}",
        "pdf": f"https://arxiv.org/pdf/{arxiv_id}",
    }


def scan_pdf_first_page_for_code(pdf_url: str, timeout: int = 15) -> str:
    """Fallback: try to download the first ~8KB of a PDF and grep for GitHub links.
    Very basic heuristic; may not work on all PDFs due to binary encoding."""
    if not pdf_url:
        return ""
    try:
        req = urllib.request.Request(pdf_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            chunk = resp.read(8192)
        # Simple binary-safe regex on bytes
        pattern = re.compile(rb"https?://github\.com/[\w\-._]+/[\w\-._]+/?[\w\-._/]*")
        matches = pattern.findall(chunk)
        if matches:
            return matches[0].decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[Linker] PDF scan error: {e}")
    return ""


def enrich_paper_links(paper: dict) -> dict:
    """Add extracted / generated links to a paper dict."""
    text = f"{paper.get('summary', '')} {paper.get('title', '')}"
    extracted = extract_links_from_text(text)
    arxiv = build_arxiv_links(paper.get("url", ""))

    # Fallback: scan PDF if no code link found
    if not extracted["code"] and arxiv.get("pdf"):
        fallback = scan_pdf_first_page_for_code(arxiv["pdf"])
        if fallback:
            extracted["code"] = fallback

    paper["links"] = {
        "abs": arxiv.get("abs", paper.get("url", "")),
        "pdf": arxiv.get("pdf", ""),
        "code": extracted["code"],
        "project": extracted["project"],
        "other": extracted["other"],
    }
    return paper
