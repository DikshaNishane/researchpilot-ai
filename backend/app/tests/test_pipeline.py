from unittest.mock import AsyncMock, patch

from app.integrations.academic_base import AcademicPaperDTO
from app.tests.conftest import auth_headers, make_sample_pdf_bytes


def _sample_mock_dtos():
    return (
        [
            AcademicPaperDTO(
                title="Mock Sample: Multi-Agent Course Generation",
                source="openalex",
                authors=[{"name": "Ada Lovelace", "affiliation": "Analytical Lab", "orcid": None}],
                abstract="This sample test fixture studies multi-agent course generation workflows with evaluation rubrics.",
                publication_year=2024,
                doi="10.1000/mock-course-001",
                venue="Sample Journal",
                source_url="https://doi.org/10.1000/mock-course-001",
                is_open_access=True,
                keywords=["agentic-ai", "education"],
            ),
            AcademicPaperDTO(
                title="Mock Sample: Evidence-Grounded Literature Reviews",
                source="arxiv",
                authors=[{"name": "Alan Turing", "affiliation": None, "orcid": None}],
                abstract="Sample fixture examining retrieval-augmented generation for citation verification and limitation tracking.",
                publication_year=2025,
                arxiv_id="2501.00001",
                venue="arXiv preprint",
                source_url="https://arxiv.org/abs/2501.00001",
                is_open_access=True,
                keywords=["rag", "citations"],
            ),
        ],
        {"openalex": 1, "arxiv": 1},
        {},
        1,
    )


def test_search_dedup_rag_citation_and_exports(client):
    headers, _ = auth_headers(client)
    pid = client.post("/api/v1/projects", headers=headers, json={"title": "Course Generation Study"}).json()["id"]

    with patch("app.api.papers.search_academic_sources", new=AsyncMock(return_value=_sample_mock_dtos())):
        r = client.post(
            "/api/v1/papers/search",
            headers=headers,
            json={"project_id": pid, "query": "agentic ai education", "sources": ["openalex", "arxiv"]},
        )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["total_found"] == 2
    assert data["deduplicated_count"] == 1
    paper_id = data["papers"][0]["id"]

    # RAG hybrid search
    rag = client.post(
        "/api/v1/rag/search",
        headers=headers,
        json={"query": "citation verification literature reviews", "project_id": pid, "top_k": 5},
    )
    assert rag.status_code == 200
    assert len(rag.json()["results"]) >= 1

    # Citation verification
    cit = client.post(
        "/api/v1/citations/verify",
        headers=headers,
        json={
            "project_id": pid,
            "paper_id": paper_id,
            "claim_text": "multi-agent course generation workflows with evaluation rubrics",
        },
    )
    assert cit.status_code == 200
    assert cit.json()["verification_status"] == "claim_supported"
    assert cit.json()["metadata_verified"] is True
    assert "@" in cit.json()["bibtex_formatted"]

    # Analytics uses real saved papers
    analytics = client.get(f"/api/v1/analytics?project_id={pid}", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_papers"] == 2
    assert analytics.json()["open_access_papers"] == 2

    # Exports: PDF, DOCX, BibTeX, RIS, CSV
    for fmt in ("pdf", "docx", "bibtex", "ris", "csv"):
        exp = client.post(
            "/api/v1/reports/export",
            headers=headers,
            json={"project_id": pid, "report_type": "literature_review", "export_format": fmt, "human_approved": True},
        )
        assert exp.status_code == 200, f"Export failed for {fmt}: {exp.text}"
        rid = exp.json()["id"]
        dl = client.get(f"/api/v1/reports/{rid}/download", headers=headers)
        assert dl.status_code == 200
        assert len(dl.content) > 20


def test_pdf_upload_extraction_and_duplicate_detection(client):
    headers, _ = auth_headers(client)
    pid = client.post("/api/v1/projects", headers=headers, json={"title": "PDF Extraction Test"}).json()["id"]
    pdf_bytes = make_sample_pdf_bytes(
        "Abstract\n"
        "This sample PDF evaluates automated educational curriculum synthesis using multi-agent pipelines\n"
        "combining structured topic analysis, scholarly paper retrieval, and evidence-grounded summarization.\n"
        "Methodology\n"
        "We test structured document chunking with preserved page numbers, section headings, and hybrid\n"
        "lexical-vector search to link every generated literature claim back to exact source passages.\n"
        "Limitations\n"
        "Evaluation in this test fixture is restricted to a small illustrative synthetic dataset."
    )

    up1 = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("sample_test_paper.pdf", pdf_bytes, "application/pdf")},
        data={"project_id": pid},
    )
    assert up1.status_code == 200, up1.text
    assert up1.json()["duplicate"] is False
    assert up1.json()["document"]["page_count"] == 1
    assert up1.json()["document"]["extraction_status"] == "completed"
    paper_id = up1.json()["paper"]["id"]

    # Duplicate upload detection
    up2 = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("sample_test_paper_copy.pdf", pdf_bytes, "application/pdf")},
        data={"project_id": pid},
    )
    assert up2.status_code == 200
    assert up2.json()["duplicate"] is True

    # Invalid non-PDF rejection
    bad = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
        data={"project_id": pid},
    )
    assert bad.status_code == 400

    # Paper detail includes extracted sections & chunks
    detail = client.get(f"/api/v1/papers/{paper_id}?project_id={pid}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["chunk_count"] >= 1
    assert len(detail.json()["sections"]) >= 1


def test_workflow_runs_gracefully_without_llm_key(client):
    headers, _ = auth_headers(client)
    pid = client.post("/api/v1/projects", headers=headers, json={"title": "Workflow Test"}).json()["id"]

    with patch("app.agents.research_agents.search_academic_sources", new=AsyncMock(return_value=_sample_mock_dtos())):
        wf = client.post(
            f"/api/v1/projects/{pid}/workflows/run",
            headers=headers,
            json={"topic": "Agentic AI course generation", "sources": ["openalex", "arxiv"]},
        )
    assert wf.status_code == 200, wf.text
    body = wf.json()
    assert body["status"] == "partial"
    assert len(body["steps"]) >= 10
    step_names = {s["agent_name"] for s in body["steps"]}
    assert "Topic Analysis Agent" in step_names
    assert "Paper Retrieval Agent" in step_names
    assert "Citation Verification Agent" in step_names
    assert "Comparison Agent" in step_names

    # Gap analysis without LLM key must return transparent 503 error (never fake gaps)
    gap = client.post("/api/v1/gaps/analyze", headers=headers, json={"project_id": pid})
    assert gap.status_code == 503
    assert gap.json()["error"]["code"] == "llm_not_configured"
