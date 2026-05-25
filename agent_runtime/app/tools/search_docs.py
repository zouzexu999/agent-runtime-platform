from __future__ import annotations

import json
from pathlib import Path
from typing import Any


_DOCS_PATH = Path(__file__).resolve().parents[2] / "data" / "docs.json"


def _load_docs() -> list[dict[str, Any]]:
    with _DOCS_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def _snippet(content: str, query: str, length: int = 120) -> str:
    if not content:
        return ""
    normalized_content = content.lower()
    normalized_query = query.lower()
    index = normalized_content.find(normalized_query) if normalized_query else -1
    if index < 0:
        return content[:length]
    start = max(0, index - 30)
    return content[start : start + length]


def search_docs(query: str) -> dict[str, list[dict[str, str]]]:
    docs = _load_docs()
    terms = [term for term in query.lower().split() if term]
    scored: list[tuple[int, dict[str, Any]]] = []

    for doc in docs:
        haystack = f"{doc.get('title', '')} {doc.get('content', '')}".lower()
        score = sum(haystack.count(term) for term in terms)
        if score > 0:
            scored.append((score, doc))

    matches = [doc for _, doc in sorted(scored, key=lambda item: item[0], reverse=True)]
    if not matches and docs:
        matches = [docs[0]]

    return {
        "matched_docs": [
            {
                "id": str(doc.get("id", "")),
                "title": str(doc.get("title", "")),
                "snippet": _snippet(str(doc.get("content", "")), query),
            }
            for doc in matches
        ]
    }
