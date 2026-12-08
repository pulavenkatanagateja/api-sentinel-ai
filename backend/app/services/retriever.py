"""FR-05 & Stage 5: TF-IDF local RAG retriever for API documentation."""

import re
from typing import Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.schemas.diagnosis import DocCitation, EvidenceItem, RequestAnalysis

_TOPIC_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "endpoint_requirements": ("endpoint", "method", "post", "get", "put", "delete", "path", "/api/", "/v1/", "/v2/"),
    "auth_requirements": ("auth", "authentication", "bearer", "jwt", "token", "oauth", "api key", "signature", "expired"),
    "required_headers": ("header", "content-type", "authorization", "x-request-id", "idempotency-key", "x-api-key"),
    "request_schema": ("schema", "payload", "body", "required field", "json", "parameter", "validation", "type"),
    "error_definitions": ("400", "401", "403", "404", "422", "429", "500", "502", "503", "504", "error code"),
    "rate_limits": ("rate limit", "quota", "requests per minute", "rpm", "rps", "burst", "retry-after", "429"),
    "timeout_limits": ("timeout", "deadline", "latency", "sla", "ms", "seconds", "504"),
    "troubleshooting": ("troubleshoot", "remediation", "verify", "check", "resolution", "debug", "mitigation"),
}


def chunk_documentation(doc_item: EvidenceItem) -> List[Dict]:
    """Split a documentation EvidenceItem into meaningful section/page chunks."""
    text = doc_item.content
    if not text.strip():
        return []

    chunks: List[Dict] = []
    current_section = doc_item.section or "General"
    current_page: Optional[int] = None
    buffer: List[str] = []

    def _flush():
        nonlocal buffer
        joined = "\n".join(buffer).strip()
        if joined:
            # Further split very long blocks (>900 chars) on blank lines
            if len(joined) > 900:
                sub_parts = [p.strip() for p in re.split(r"\n\s*\n", joined) if p.strip()]
                for sp in sub_parts:
                    chunks.append(
                        {
                            "evidence_id": doc_item.evidence_id,
                            "filename": doc_item.filename,
                            "section": current_section,
                            "page_number": current_page,
                            "text": sp,
                        }
                    )
            else:
                chunks.append(
                    {
                        "evidence_id": doc_item.evidence_id,
                        "filename": doc_item.filename,
                        "section": current_section,
                        "page_number": current_page,
                        "text": joined,
                    }
                )
        buffer = []

    for line in text.splitlines():
        s = line.strip()
        page_match = re.match(r"^\[Page\s+(\d+)\]$", s, re.I)
        if page_match:
            _flush()
            current_page = int(page_match.group(1))
            continue
        if s.startswith("#"):
            _flush()
            current_section = s.lstrip("#").strip() or current_section
            buffer.append(line)
            continue
        buffer.append(line)

    _flush()

    for idx, ch in enumerate(chunks):
        ch["chunk_index"] = idx
    return chunks


def _detect_topics(text: str) -> List[str]:
    low = text.lower()
    topics = [topic for topic, kws in _TOPIC_KEYWORDS.items() if any(kw in low for kw in kws)]
    return topics


def retrieve_documentation(
    evidence_items: List[EvidenceItem],
    request_analysis: RequestAnalysis,
    top_k: int = 5,
) -> Tuple[List[DocCitation], List[Dict]]:
    """
    Index supplied API documentation chunks using TF-IDF and retrieve the most relevant sections.
    Never fabricates references; only returns chunks present in evidence_items.
    Returns (citations, all_chunks_for_explorer).
    """
    doc_items = [e for e in evidence_items if e.source_type == "documentation"]
    all_chunks: List[Dict] = []
    for item in doc_items:
        all_chunks.extend(chunk_documentation(item))

    if not all_chunks:
        return [], []

    # Build diagnostic search query from request analysis and error/log snippets
    query_parts: List[str] = []
    if request_analysis.endpoint:
        query_parts.append(request_analysis.endpoint)
    if request_analysis.method:
        query_parts.append(request_analysis.method)
    if request_analysis.status_code:
        query_parts.append(str(request_analysis.status_code))
    query_parts.extend(request_analysis.invalid_payload_fields)
    query_parts.extend(request_analysis.missing_headers)
    query_parts.extend(request_analysis.auth_issues)
    for item in evidence_items:
        if item.source_type in {"error_message", "response_log"}:
            query_parts.append(item.content[:400])

    query = " ".join(query_parts).strip() or "API endpoint requirements error rate limit timeout authentication"

    corpus = [f"{c['section']} {c['text']}" for c in all_chunks]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=3000)
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus + [query])
        doc_vecs = tfidf_matrix[:-1]
        query_vec = tfidf_matrix[-1]
        sims = cosine_similarity(query_vec, doc_vecs).flatten()
    except ValueError:
        # Fallback if vocabulary is empty (e.g., all stop words)
        sims = [0.1] * len(all_chunks)

    scored: List[Tuple[float, Dict]] = []
    ep_lower = (request_analysis.endpoint or "").lower()
    status_str = str(request_analysis.status_code) if request_analysis.status_code else ""

    for chunk, sim in zip(all_chunks, sims):
        boost = 0.0
        chunk_low = chunk["text"].lower()
        sec_low = chunk["section"].lower()
        if ep_lower and ep_lower in chunk_low:
            boost += 0.15
        if status_str and status_str in chunk_low:
            boost += 0.12
        if any(f.lower() in chunk_low for f in request_analysis.invalid_payload_fields):
            boost += 0.12
        if any(h.lower() in chunk_low for h in request_analysis.missing_headers):
            boost += 0.10
        if "error" in sec_low or "troubleshoot" in sec_low:
            boost += 0.05
        total_score = min(1.0, float(sim) + boost)
        scored.append((total_score, chunk))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    citations: List[DocCitation] = []
    for score, chunk in scored[:top_k]:
        if score < 0.04 and len(citations) >= 1:
            continue
        snippet = chunk["text"][:650].strip()
        citations.append(
            DocCitation(
                evidence_id=chunk["evidence_id"],
                filename=chunk["filename"],
                section=chunk["section"],
                page_number=chunk["page_number"],
                chunk_index=chunk["chunk_index"],
                relevance_score=round(score, 3),
                snippet=snippet,
                matched_topics=_detect_topics(f"{chunk['section']} {snippet}"),
            )
        )

    return citations, all_chunks
