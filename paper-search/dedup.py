import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _normalize_id(raw_id: str) -> str:
    """Normalize arXiv ID for deduplication."""
    # e.g. 'http://arxiv.org/abs/2501.12345v1' -> '2501.12345'
    m = re.search(r"(\d{4}\.\d+)(?:v\d+)?$", raw_id)
    if m:
        return m.group(1)
    m = re.search(r"(arxiv:)?(.+)$", raw_id.lower())
    if m:
        return m.group(2).strip()
    return raw_id.strip()


def load_seen(state_path: str | Path) -> set[str]:
    """Load the set of already-seen paper IDs."""
    path = Path(state_path)
    if not path.exists():
        return set()
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return set(data.get("seen", []))
    except Exception as e:
        print(f"[Dedup] Load error: {e}")
        return set()


def save_seen(state_path: str | Path, seen: set[str]) -> None:
    """Persist seen IDs to disk."""
    path = Path(state_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "seen": sorted(seen),
            },
            f,
            ensure_ascii=False,
            indent=2,
        )


def mark_seen(state_path: str | Path, paper_ids: list[str]) -> None:
    """Mark a list of paper IDs as seen."""
    seen = load_seen(state_path)
    for pid in paper_ids:
        seen.add(_normalize_id(pid))
    save_seen(state_path, seen)


def filter_new_papers(papers: list[dict], state_path: str | Path, since_days: int = 7) -> list[dict]:
    """Filter papers to only those published in the last N days and not already seen."""
    seen = load_seen(state_path)
    cutoff = datetime.now(timezone.utc) - timedelta(days=since_days)
    new_papers = []
    for p in papers:
        pub_str = p.get("published", "")
        try:
            # arXiv dates are ISO-like; handle Z suffix
            pub_dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
        except Exception:
            pub_dt = datetime.now(timezone.utc)
        if pub_dt < cutoff:
            continue
        pid = _normalize_id(p.get("id", p.get("url", "")))
        if pid in seen:
            continue
        new_papers.append(p)
    return new_papers


def dedup_papers(papers: list[dict]) -> list[dict]:
    """In-memory deduplication by normalized ID, keeping the first occurrence."""
    seen = set()
    result = []
    for p in papers:
        pid = _normalize_id(p.get("id", p.get("url", "")))
        if pid not in seen:
            seen.add(pid)
            result.append(p)
    return result
