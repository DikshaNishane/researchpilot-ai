import re
from typing import Optional
import unicodedata


def normalize_title(title: str) -> str:
    if not title:
        return ""
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:480]


def normalize_doi(doi: Optional[str]) -> Optional[str]:
    if not doi:
        return None
    cleaned = doi.strip()
    cleaned = re.sub(r"^https?://(dx\.)?doi\.org/", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip().lower()
    if not cleaned:
        return None
    return cleaned if cleaned.startswith("10.") else None


def title_similarity(a: str, b: str) -> float:
    ta = set(normalize_title(a).split())
    tb = set(normalize_title(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def extract_keywords_from_text(text: str, top_k: int = 8) -> list[str]:
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "have", "has", "been", "being", "into", "using", "used", "based", "paper",
        "study", "research", "results", "method", "methods", "approach", "model",
        "models", "data", "analysis", "system", "systems", "which", "their", "more",
        "than", "also", "such", "these", "those", "between", "through", "about",
        "over", "under", "across", "within", "without", "among", "during", "while",
        "where", "when", "what", "how", "why", "can", "could", "should", "would",
        "will", "may", "might", "not", "but", "our", "its", "they", "them", "then",
        "show", "shows", "proposed", "propose", "evaluate", "evaluation", "new",
        "however", "both", "each", "most", "some", "many", "very", "well", "high",
    }
    words = re.findall(r"\b[a-zA-Z][a-zA-Z\-]{3,}\b", (text or "").lower())
    counts: dict[str, int] = {}
    for w in words:
        if w in stop:
            continue
        counts[w] = counts.get(w, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in ranked[:top_k]]


def token_overlap_ratio(claim: str, evidence: str) -> float:
    stop = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "have", "has", "been", "into", "using", "also", "than", "then", "they", "them",
        "not", "but", "can", "may", "its", "our", "their", "which", "while", "where",
    }
    c_tokens = {w for w in re.findall(r"\b[a-z0-9]{3,}\b", (claim or "").lower()) if w not in stop}
    e_tokens = {w for w in re.findall(r"\b[a-z0-9]{3,}\b", (evidence or "").lower()) if w not in stop}
    if not c_tokens or not e_tokens:
        return 0.0
    return round(len(c_tokens & e_tokens) / len(c_tokens), 3)


def safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._\-]", "_", name or "file")
    return cleaned[:160] or "file"


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)
