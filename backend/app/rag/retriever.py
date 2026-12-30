from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.paper import DocumentChunk, EmbeddingRecord, Paper, ProjectPaper
from app.rag.embedder import (
    bm25_like_keyword_score,
    chunk_text_with_metadata,
    compute_embedding,
    cosine_similarity,
    local_hashed_embedding,
)


async def index_paper_abstract_if_needed(db: Session, paper: Paper) -> int:
    """Ensure metadata-only papers with abstracts also participate in RAG retrieval."""
    existing = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.paper_id == paper.id, DocumentChunk.document_id.is_(None))
        .count()
    )
    if existing > 0 or not paper.abstract:
        return 0

    chunks = chunk_text_with_metadata(
        f"{paper.title}\n\n{paper.abstract}",
        section_title="Abstract",
        page_number=None,
        start_index=0,
    )
    created = 0
    for ch in chunks:
        chunk_model = DocumentChunk(
            paper_id=paper.id,
            document_id=None,
            chunk_identifier=f"{paper.id[:8]}-abs-{ch.chunk_index}",
            chunk_index=ch.chunk_index,
            section_title=ch.section_title,
            page_number=None,
            source_url=paper.source_url,
            content=ch.content,
            token_estimate=ch.token_estimate,
        )
        db.add(chunk_model)
        db.flush()
        vec, provider, model_name = await compute_embedding(ch.content)
        db.add(
            EmbeddingRecord(
                chunk_id=chunk_model.id,
                provider=provider,
                model_name=model_name,
                dimensions=len(vec),
                vector_json=vec,
            )
        )
        created += 1
    db.commit()
    return created


async def index_document_chunks(
    db: Session,
    *,
    paper: Paper,
    document_id: str,
    page_texts: List[tuple[int, str, Optional[str]]],
) -> int:
    """Chunk extracted PDF pages while preserving page numbers and section titles."""
    created = 0
    global_idx = 0
    for page_num, text, section_title in page_texts:
        payloads = chunk_text_with_metadata(
            text,
            section_title=section_title or f"Page {page_num}",
            page_number=page_num,
            start_index=global_idx,
        )
        for ch in payloads:
            chunk_model = DocumentChunk(
                paper_id=paper.id,
                document_id=document_id,
                chunk_identifier=f"{document_id[:8]}-p{page_num}-{ch.chunk_index}",
                chunk_index=ch.chunk_index,
                section_title=ch.section_title,
                page_number=ch.page_number,
                source_url=paper.source_url,
                content=ch.content,
                token_estimate=ch.token_estimate,
            )
            db.add(chunk_model)
            db.flush()
            vec, provider, model_name = await compute_embedding(ch.content)
            db.add(
                EmbeddingRecord(
                    chunk_id=chunk_model.id,
                    provider=provider,
                    model_name=model_name,
                    dimensions=len(vec),
                    vector_json=vec,
                )
            )
            global_idx += 1
            created += 1
    db.commit()
    return created


async def hybrid_retrieve(
    db: Session,
    *,
    owner_id: str,
    query: str,
    project_id: Optional[str] = None,
    paper_ids: Optional[List[str]] = None,
    top_k: int = 8,
    hybrid: bool = True,
) -> tuple[List[Dict], str]:
    """Retrieve ranked evidence passages combining cosine vector similarity and keyword overlap."""
    q = (
        db.query(DocumentChunk, Paper, EmbeddingRecord)
        .join(Paper, DocumentChunk.paper_id == Paper.id)
        .outerjoin(EmbeddingRecord, EmbeddingRecord.chunk_id == DocumentChunk.id)
        .filter(Paper.owner_id == owner_id)
    )
    if project_id:
        q = q.join(ProjectPaper, ProjectPaper.paper_id == Paper.id).filter(ProjectPaper.project_id == project_id)
    if paper_ids:
        q = q.filter(Paper.id.in_(paper_ids))

    rows = q.limit(1200).all()
    if not rows:
        return [], "none"

    query_vec, query_provider, _ = await compute_embedding(query)
    fallback_local_vec = local_hashed_embedding(query) if query_provider != "local-hashed-tfidf" else query_vec

    scored: List[Dict] = []
    seen_content = set()
    used_provider = query_provider

    for chunk, paper, emb in rows:
        dedupe_key = (paper.id, chunk.content[:140].lower())
        if dedupe_key in seen_content:
            continue
        seen_content.add(dedupe_key)

        if emb and emb.vector_json:
            target_q_vec = query_vec if len(query_vec) == len(emb.vector_json) else fallback_local_vec
            if len(target_q_vec) == len(emb.vector_json):
                vec_score = max(0.0, cosine_similarity(target_q_vec, emb.vector_json))
                used_provider = emb.provider
            else:
                vec_score = 0.0
        else:
            vec_score = max(0.0, cosine_similarity(fallback_local_vec, local_hashed_embedding(chunk.content)))
            used_provider = "local-hashed-tfidf"

        kw_score = bm25_like_keyword_score(query, chunk.content) if hybrid else 0.0
        combined = (0.55 * vec_score + 0.45 * kw_score) if hybrid else vec_score

        scored.append(
            {
                "chunk_id": chunk.id,
                "chunk_identifier": chunk.chunk_identifier,
                "paper_id": paper.id,
                "paper_title": paper.title,
                "document_id": chunk.document_id,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title,
                "source_url": chunk.source_url or paper.source_url,
                "content": chunk.content,
                "vector_score": round(vec_score, 4),
                "keyword_score": round(kw_score, 4),
                "combined_score": round(combined, 4),
                "embedding_provider": emb.provider if emb else "local-hashed-tfidf",
            }
        )

    scored.sort(key=lambda item: item["combined_score"], reverse=True)
    return scored[:top_k], used_provider
