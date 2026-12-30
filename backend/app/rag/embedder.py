from dataclasses import dataclass
import hashlib
import math
import re
from typing import List, Optional, Tuple

import httpx

from app.core.config import settings
from app.utils.text import estimate_tokens

LOCAL_DIM = 256


@dataclass
class ChunkPayload:
    chunk_index: int
    content: str
    section_title: Optional[str]
    page_number: Optional[int]
    token_estimate: int


def chunk_text_with_metadata(
    text: str,
    *,
    section_title: Optional[str] = None,
    page_number: Optional[int] = None,
    chunk_size: int = 900,
    overlap: int = 160,
    start_index: int = 0,
) -> List[ChunkPayload]:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned:
        return []

    chunks: List[ChunkPayload] = []
    if len(cleaned) <= chunk_size:
        chunks.append(
            ChunkPayload(
                chunk_index=start_index,
                content=cleaned,
                section_title=section_title,
                page_number=page_number,
                token_estimate=estimate_tokens(cleaned),
            )
        )
        return chunks

    pos = 0
    idx = start_index
    while pos < len(cleaned):
        end = min(pos + chunk_size, len(cleaned))
        if end < len(cleaned):
            # Try to break cleanly at sentence or whitespace boundary
            boundary = max(cleaned.rfind(". ", pos + chunk_size // 2, end), cleaned.rfind(" ", pos + chunk_size // 2, end))
            if boundary > pos:
                end = boundary + 1
        snippet = cleaned[pos:end].strip()
        if snippet:
            chunks.append(
                ChunkPayload(
                    chunk_index=idx,
                    content=snippet,
                    section_title=section_title,
                    page_number=page_number,
                    token_estimate=estimate_tokens(snippet),
                )
            )
            idx += 1
        if end >= len(cleaned):
            break
        pos = max(end - overlap, pos + 1)
    return chunks


def _tokenize(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-zA-Z0-9]{2,}", (text or "").lower()) if len(t) <= 40]


def local_hashed_embedding(text: str, dim: int = LOCAL_DIM) -> List[float]:
    """
    Deterministic lightweight lexical/bigram vector embedder for offline local dev.
    Requires no external model download or GPU. Clearly labeled as `local-hashed-tfidf`.
    """
    tokens = _tokenize(text)
    if not tokens:
        return [0.0] * dim

    vec = [0.0] * dim
    features = list(tokens)
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i+1]}")

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        bucket = val % dim
        sign = 1.0 if ((val >> 32) & 1) == 0 else -1.0
        vec[bucket] += sign

    # Sublinear scaling + L2 normalization
    vec = [math.copysign(math.log1p(abs(v)), v) if v != 0 else 0.0 for v in vec]
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


async def compute_embedding(text: str) -> Tuple[List[float], str, str]:
    """Returns (vector, provider_name, model_name)."""
    use_gemini = (
        settings.embedding_provider in ("auto", "gemini")
        and bool(settings.gemini_api_key)
    )
    if use_gemini:
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent"
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    url,
                    params={"key": settings.gemini_api_key},
                    json={"content": {"parts": [{"text": text[:6000]}]}},
                )
                resp.raise_for_status()
                values = (resp.json().get("embedding") or {}).get("values")
                if values and isinstance(values, list):
                    return [float(x) for x in values], "gemini", "text-embedding-004"
        except Exception:
            pass

    return local_hashed_embedding(text), "local-hashed-tfidf", "blake2b-ngram-256"


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def bm25_like_keyword_score(query: str, content: str) -> float:
    q_tokens = set(_tokenize(query))
    if not q_tokens:
        return 0.0
    c_tokens = _tokenize(content)
    if not c_tokens:
        return 0.0
    freq = {}
    for t in c_tokens:
        freq[t] = freq.get(t, 0) + 1
    score = 0.0
    doc_len = len(c_tokens)
    k1 = 1.5
    b = 0.75
    avg_len = 140.0
    for q in q_tokens:
        tf = freq.get(q, 0)
        if tf > 0:
            score += (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * (doc_len / avg_len)))
    return min(1.0, score / (len(q_tokens) * 1.6))
