from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import settings
from app.integrations.academic_base import AcademicPaperDTO
from app.integrations.llm.base import LLMResponse
from app.integrations.llm.providers import generate_with_failover
from app.integrations.openalex import OpenAlexAdapter
from app.integrations.semantic_scholar import SemanticScholarAdapter
from app.tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_semantic_scholar_adapter_parsing():
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "data": [
            {
                "paperId": "s2-abc123",
                "title": "Sample Semantic Scholar Work",
                "abstract": "Evaluates hybrid RAG for scholarly reviews.",
                "year": 2025,
                "authors": [{"name": "Ada Lovelace"}],
                "venue": "AI Review",
                "externalIds": {"DOI": "10.9999/s2.001", "ArXiv": "2503.00001"},
                "url": "https://www.semanticscholar.org/paper/s2-abc123",
                "openAccessPdf": {"url": "https://example.org/s2.pdf"},
                "citationCount": 17,
                "fieldsOfStudy": ["Computer Science"],
            }
        ]
    }
    mock_client = AsyncMock()
    mock_client.get.return_value = mock_resp
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    with patch("app.integrations.semantic_scholar.httpx.AsyncClient", return_value=mock_cm):
        items = await SemanticScholarAdapter().search("hybrid rag", max_results=2)
    assert len(items) == 1
    assert items[0].source == "semanticscholar"
    assert items[0].doi == "10.9999/s2.001"
    assert items[0].is_open_access is True


@pytest.mark.asyncio
async def test_openalex_passes_optional_api_key(monkeypatch):
    monkeypatch.setattr(settings, "openalex_api_key", "test-oa-placeholder")
    captured_params = {}
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"results": []}

    async def fake_get(_url, params=None, headers=None):
        captured_params.update(params or {})
        return mock_resp

    mock_client = AsyncMock()
    mock_client.get.side_effect = fake_get
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    with patch("app.integrations.openalex.httpx.AsyncClient", return_value=mock_cm):
        await OpenAlexAdapter().search("rag", max_results=1)
    assert captured_params.get("api_key") == "test-oa-placeholder"


@pytest.mark.asyncio
async def test_llm_failover_switches_to_groq_on_primary_failure(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "dummy-g")
    monkeypatch.setattr(settings, "groq_api_key", "dummy-q")
    monkeypatch.setattr(settings, "llm_provider", "gemini")
    monkeypatch.setattr(settings, "llm_fallback_order", "gemini,groq")

    fake_gemini = MagicMock()
    fake_gemini.generate = AsyncMock(side_effect=RuntimeError("429 quota exceeded"))

    fake_groq = MagicMock()
    fake_groq.generate = AsyncMock(
        return_value=LLMResponse(content='{"ok": true}', provider="groq", model="llama-test", total_tokens=42)
    )

    def _factory(name: str):
        return fake_gemini if name == "gemini" else fake_groq

    with patch("app.integrations.llm.providers.get_provider_instance", side_effect=_factory):
        resp, attempts, used_fallback = await generate_with_failover("test prompt")
    assert resp.provider == "groq"
    assert attempts == 2
    assert used_fallback is True


def test_knowledge_graph_authors_coverage_audit_and_six_state_citations(client):
    headers, _ = auth_headers(client)
    pid = client.post("/api/v1/projects", headers=headers, json={"title": "Eval Study"}).json()["id"]

    labelled_dtos = (
        [
            AcademicPaperDTO(
                title="Sample A: Agentic Course Generation",
                source="openalex",
                authors=[{"name": "Grace Hopper", "affiliation": "MIT", "orcid": None}],
                abstract="Autonomous educational course generation with multi-agent rubric evaluation.",
                publication_year=2024,
                doi="10.1000/eval-a",
                source_url="https://doi.org/10.1000/eval-a",
                is_open_access=True,
                keywords=["education", "agents"],
            ),
            AcademicPaperDTO(
                title="Sample B: Citation Grounding Evaluation",
                source="semanticscholar",
                authors=[{"name": "Grace Hopper", "affiliation": "MIT", "orcid": None}],
                abstract="Citation verification checks claim overlap against exact source passages and page numbers.",
                publication_year=2025,
                doi="10.1000/eval-b",
                source_url="https://doi.org/10.1000/eval-b",
                is_open_access=False,
                keywords=["citations", "rag"],
            ),
        ],
        {"openalex": 1, "semanticscholar": 1},
        {},
        0,
    )

    with patch("app.api.papers.search_academic_sources", new=AsyncMock(return_value=labelled_dtos)):
        res = client.post(
            "/api/v1/papers/search",
            headers=headers,
            json={"project_id": pid, "query": "course generation citation grounding", "sources": ["openalex", "semanticscholar"]},
        )
    assert res.status_code == 200
    paper_a = res.json()["papers"][0]["id"]
    paper_b = res.json()["papers"][1]["id"]

    # 6-state citation verification checks
    c_meta = client.post("/api/v1/citations/verify", headers=headers, json={"project_id": pid, "paper_id": paper_a})
    assert c_meta.json()["verification_status"] == "metadata_verified"

    c_sup = client.post(
        "/api/v1/citations/verify",
        headers=headers,
        json={"project_id": pid, "paper_id": paper_a, "claim_text": "autonomous educational course generation rubric evaluation"},
    )
    assert c_sup.json()["verification_status"] == "claim_supported"

    c_unsup = client.post(
        "/api/v1/citations/verify",
        headers=headers,
        json={"project_id": pid, "paper_id": paper_a, "claim_text": "quantum superconductivity at room temperature"},
    )
    assert c_unsup.json()["verification_status"] == "claim_unsupported"

    # Quantitative RAG retrieval evaluation (Precision@1 on clearly-labelled fixture)
    rag = client.post("/api/v1/rag/search", headers=headers, json={"project_id": pid, "query": "claim overlap page numbers citation verification", "top_k": 2})
    hits = rag.json()["results"]
    assert len(hits) >= 1
    assert hits[0]["paper_id"] == paper_b  # Exact expected top-1 hit (Precision@1 = 1.0 on fixture)

    # Knowledge Graph
    kg = client.get(f"/api/v1/knowledge-graph?project_id={pid}", headers=headers)
    assert kg.status_code == 200
    assert kg.json()["summary"]["paper_nodes"] == 2
    assert kg.json()["summary"]["author_nodes"] == 1
    assert kg.json()["summary"]["edge_count"] >= 4

    # Author & Institution Analytics
    au = client.get(f"/api/v1/analytics/authors?project_id={pid}", headers=headers)
    assert au.status_code == 200
    assert au.json()["top_authors"][0]["name"] == "Grace Hopper"
    assert au.json()["top_authors"][0]["papers"] == 2
    assert au.json()["top_institutions"][0]["name"] == "MIT"

    # Source Coverage & Reproducibility
    cov = client.get(f"/api/v1/projects/{pid}/source-coverage", headers=headers)
    assert cov.status_code == 200
    assert cov.json()["total_papers"] == 2
    assert cov.json()["with_doi"] == 2
    assert len(cov.json()["reproducible_searches"]) == 1

    # Usage & Audit Logs (boolean credentials only — zero secret values)
    usage = client.get("/api/v1/system/usage", headers=headers)
    assert usage.status_code == 200
    assert isinstance(usage.json()["credentials_configured"]["gemini_api_key"], bool)

    audit = client.get("/api/v1/system/audit-logs", headers=headers)
    assert audit.status_code == 200
    assert any(a["action"] == "auth_register" for a in audit.json())
