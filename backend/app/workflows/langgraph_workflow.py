from datetime import datetime, timezone
import time
from typing import Any, Callable, Dict, List, Optional, TypedDict

from sqlalchemy.orm import Session

try:
    from langgraph.graph import END, StateGraph  # type: ignore
    LANGGRAPH_AVAILABLE = True
except (ImportError, OSError):
    LANGGRAPH_AVAILABLE = False
    END = "__end__"

    class _FallbackCompiledGraph:
        def __init__(self, entry: str, nodes: Dict[str, Callable], edges: Dict[str, str], cond_edges: Dict[str, tuple]):
            self._entry = entry
            self._nodes = nodes
            self._edges = edges
            self._cond_edges = cond_edges

        async def ainvoke(self, state: Dict[str, Any]) -> Dict[str, Any]:
            current = self._entry
            ctx = dict(state)
            visited = 0
            while current and current != END and visited < 50:
                visited += 1
                fn = self._nodes[current]
                update = await fn(ctx)
                if isinstance(update, dict):
                    ctx.update(update)
                if current in self._cond_edges:
                    router, mapping = self._cond_edges[current]
                    branch = router(ctx)
                    current = mapping.get(branch, END)
                else:
                    current = self._edges.get(current, END)
            return ctx

    class StateGraph:  # type: ignore[no-redef]
        """Pure-Python fallback mirroring LangGraph's StateGraph API when native extensions are blocked."""

        def __init__(self, _state_schema):
            self._entry = ""
            self._nodes: Dict[str, Callable] = {}
            self._edges: Dict[str, str] = {}
            self._cond_edges: Dict[str, tuple] = {}

        def add_node(self, name: str, fn: Callable):
            self._nodes[name] = fn

        def set_entry_point(self, name: str):
            self._entry = name

        def add_edge(self, src: str, dst: str):
            self._edges[src] = dst

        def add_conditional_edges(self, src: str, router: Callable, mapping: Dict[str, str]):
            self._cond_edges[src] = (router, mapping)

        def compile(self):
            return _FallbackCompiledGraph(self._entry, self._nodes, self._edges, self._cond_edges)

from app.agents.research_agents import (
    run_citation_verification_agent,
    run_comparison_agent,
    run_gap_discovery_agent,
    run_literature_review_agent,
    run_methodology_analysis_agent,
    run_paper_retrieval_agent,
    run_paper_screening_agent,
    run_pdf_processing_agent,
    run_quality_reviewer_agent,
    run_research_question_agent,
    run_search_strategy_agent,
    run_summarization_agent,
    run_topic_analysis_agent,
)
from app.core.config import settings
from app.core.exceptions import LLMNotConfiguredError
from app.models.analysis import AgentStepLog, AgentWorkflowRun, LiteratureReview
from app.models.paper import ProjectPaper
from app.models.project import ResearchProject


class ResearchWorkflowState(TypedDict, total=False):
    run_id: str
    project_id: str
    owner_id: str
    topic: str
    domain: Optional[str]
    keywords: List[str]
    sources: List[str]
    year_from: Optional[int]
    year_to: Optional[int]
    inclusion_criteria: Optional[str]
    max_per_source: int
    expanded_keywords: List[str]
    search_queries: List[str]
    paper_count: int
    total_tokens: int
    llm_configured: bool
    review_id: Optional[str]
    step_order: int
    summary_map: Dict[str, Any]
    early_stop_reason: Optional[str]


def _record_step(
    db: Session,
    run_id: str,
    step_order: int,
    agent_name: str,
    status: str,
    summary: str,
    output_json: Dict[str, Any],
    duration_ms: int,
    tokens_used: int = 0,
    error_message: Optional[str] = None,
    retry_count: int = 0,
    model_provider: Optional[str] = None,
    model_identifier: Optional[str] = None,
    input_metadata_json: Optional[Dict[str, Any]] = None,
    human_approval_status: str = "not_required",
) -> None:
    ended_at = datetime.now(timezone.utc)
    started_at = ended_at
    run = db.query(AgentWorkflowRun).filter(AgentWorkflowRun.id == run_id).first()
    db.add(
        AgentStepLog(
            run_id=run_id,
            agent_name=agent_name,
            step_order=step_order,
            status=status,
            summary=summary,
            output_json=output_json,
            duration_ms=duration_ms,
            tokens_used=tokens_used,
            retry_count=retry_count,
            model_provider=model_provider or (run.llm_provider_used if run else None),
            model_identifier=model_identifier or (run.llm_model_used if run else None),
            input_metadata_json=input_metadata_json or {},
            human_approval_status="awaiting_approval" if agent_name == "Report Generation Agent" and status == "pending" else human_approval_status,
            started_at=started_at,
            ended_at=ended_at,
            error_message=error_message,
        )
    )
    if run:
        run.current_stage = agent_name
        run.total_tokens_used = (run.total_tokens_used or 0) + tokens_used
    db.commit()


def build_research_graph(db: Session):
    """Build the 14-agent LangGraph StateGraph with conditional routing and human approval gate."""

    def _project(state: ResearchWorkflowState) -> ResearchProject:
        return db.query(ResearchProject).filter(ResearchProject.id == state["project_id"]).first()

    async def node_topic_analysis(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        try:
            res, tokens, prov, model = await run_topic_analysis_agent(
                db, _project(state), state["topic"], state.get("domain"), state.get("keywords", [])
            )
            run = db.query(AgentWorkflowRun).filter(AgentWorkflowRun.id == state["run_id"]).first()
            if run:
                run.llm_provider_used = prov
                run.llm_model_used = model
                db.commit()
            _record_step(
                db, state["run_id"], order, "Topic Analysis Agent", "completed",
                f"Refined scope and extracted {len(res.get('expanded_keywords', []))} keywords ({res.get('mode')}).",
                res, int((time.monotonic() - t0) * 1000), tokens,
            )
            return {
                "expanded_keywords": res.get("expanded_keywords", []),
                "total_tokens": state.get("total_tokens", 0) + tokens,
                "step_order": order,
            }
        except Exception as exc:
            _record_step(db, state["run_id"], order, "Topic Analysis Agent", "failed", str(exc), {}, int((time.monotonic() - t0) * 1000), error_message=str(exc))
            return {"step_order": order, "expanded_keywords": state.get("keywords", [])}

    async def node_search_strategy(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        res, tokens = await run_search_strategy_agent(
            db, _project(state), state["topic"], state.get("expanded_keywords", []), state.get("sources", [])
        )
        _record_step(
            db, state["run_id"], order, "Search Strategy Agent", "completed",
            f"Prepared {len(res['search_queries'])} query variation(s) across {', '.join(res['sources'])}.",
            res, int((time.monotonic() - t0) * 1000), tokens,
        )
        return {"search_queries": res["search_queries"], "step_order": order}

    async def node_paper_retrieval(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        res, _ = await run_paper_retrieval_agent(
            db,
            state["owner_id"],
            state["project_id"],
            state.get("search_queries", [state["topic"]]),
            state.get("sources", ["openalex", "crossref", "arxiv"]),
            state.get("year_from"),
            state.get("year_to"),
            state.get("max_per_source", 8),
        )
        existing_total = db.query(ProjectPaper).filter(ProjectPaper.project_id == state["project_id"]).count()
        status = "completed" if existing_total > 0 else "skipped"
        summary = f"Retrieved {res['retrieved']} paper(s) ({res['newly_saved']} new, {res['deduplicated']} deduplicated). Total in project: {existing_total}."
        if res.get("source_errors"):
            summary += f" Partial source notices: {list(res['source_errors'].keys())}."
        _record_step(db, state["run_id"], order, "Paper Retrieval Agent", status, summary, res, int((time.monotonic() - t0) * 1000))
        return {"paper_count": existing_total, "step_order": order}

    def route_after_retrieval(state: ResearchWorkflowState) -> str:
        if state.get("paper_count", 0) == 0:
            return "no_papers"
        return "continue"

    async def node_paper_screening(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        res = await run_paper_screening_agent(
            db, _project(state), state["topic"], state.get("expanded_keywords", []),
            state.get("year_from"), state.get("year_to"), state.get("inclusion_criteria"),
        )
        _record_step(
            db, state["run_id"], order, "Paper Screening Agent", "completed",
            f"Screened {res['total_screened']} paper(s): {res['included']} included, {res['excluded']} excluded.",
            res, int((time.monotonic() - t0) * 1000),
        )
        return {"step_order": order}

    async def node_pdf_processing(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        res = await run_pdf_processing_agent(db, state["project_id"])
        _record_step(
            db, state["run_id"], order, "PDF Processing Agent", "completed",
            f"Indexed corpus: {res['full_text_papers']} full-text, {res['metadata_only_papers']} metadata-only, {res['total_chunks']} RAG chunk(s).",
            res, int((time.monotonic() - t0) * 1000),
        )
        return {"step_order": order}

    async def node_summarization(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        if not state.get("llm_configured"):
            _record_step(
                db, state["run_id"], order, "Research Summarization Agent", "skipped",
                "Skipped: configure GEMINI_API_KEY, GROQ_API_KEY, or OPENROUTER_API_KEY for AI summaries.",
                {"skipped": True}, int((time.monotonic() - t0) * 1000),
            )
            return {"step_order": order}
        res, tokens = await run_summarization_agent(db, state["project_id"])
        _record_step(
            db, state["run_id"], order, "Research Summarization Agent", "completed",
            f"Generated structured summaries for {res['summarized']} paper(s).",
            res, int((time.monotonic() - t0) * 1000), tokens,
        )
        return {"total_tokens": state.get("total_tokens", 0) + tokens, "step_order": order}

    async def node_methodology(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        res = await run_methodology_analysis_agent(db, state["project_id"])
        _record_step(
            db, state["run_id"], order, "Methodology Analysis Agent", "completed",
            f"Aggregated {len(res['unique_models_or_methods'])} method(s) and {len(res['unique_datasets'])} dataset(s).",
            res, int((time.monotonic() - t0) * 1000),
        )
        return {"step_order": order}

    async def node_comparison(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        comp, tokens = await run_comparison_agent(db, state["project_id"], use_llm=bool(state.get("llm_configured")))
        _record_step(
            db, state["run_id"], order, "Comparison Agent", "completed",
            f"Built comparison matrix across {len(comp.paper_ids)} paper(s).",
            {"comparison_id": comp.id, "paper_count": len(comp.paper_ids)},
            int((time.monotonic() - t0) * 1000), tokens,
        )
        return {"total_tokens": state.get("total_tokens", 0) + tokens, "step_order": order}

    async def node_gap_discovery(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        if not state.get("llm_configured"):
            _record_step(
                db, state["run_id"], order, "Research Gap Discovery Agent", "skipped",
                "Skipped: LLM API key required for evidence-based research gap synthesis.",
                {"skipped": True}, int((time.monotonic() - t0) * 1000),
            )
            return {"step_order": order}
        try:
            gaps, tokens = await run_gap_discovery_agent(db, state["owner_id"], _project(state))
            _record_step(
                db, state["run_id"], order, "Research Gap Discovery Agent", "completed",
                f"Suggested {len(gaps)} evidence-backed research gap(s) for human review.",
                {"gap_count": len(gaps)}, int((time.monotonic() - t0) * 1000), tokens,
            )
            return {"total_tokens": state.get("total_tokens", 0) + tokens, "step_order": order}
        except LLMNotConfiguredError as exc:
            _record_step(db, state["run_id"], order, "Research Gap Discovery Agent", "skipped", exc.message, {}, int((time.monotonic() - t0) * 1000))
            return {"step_order": order}

    async def node_research_questions(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        rqs, objs, tokens = await run_research_question_agent(db, _project(state))
        _record_step(
            db, state["run_id"], order, "Research Question Agent", "completed",
            f"Drafted {len(rqs)} research question(s) and {len(objs)} objective(s).",
            {"research_questions": rqs, "research_objectives": objs},
            int((time.monotonic() - t0) * 1000), tokens,
        )
        return {"total_tokens": state.get("total_tokens", 0) + tokens, "step_order": order}

    async def node_citation_verification(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        res = await run_citation_verification_agent(db, state["project_id"])
        _record_step(
            db, state["run_id"], order, "Citation Verification Agent", "completed",
            f"Checked {res['checked']} paper(s): {res['metadata_only']} metadata-complete, {res['verified']} claim-verified, {res['flagged']} flagged.",
            res, int((time.monotonic() - t0) * 1000),
        )
        return {"step_order": order}

    async def node_literature_review(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        if not state.get("llm_configured"):
            _record_step(
                db, state["run_id"], order, "Literature Review Agent", "skipped",
                "Skipped: LLM API key required to draft prose literature review.",
                {"skipped": True}, int((time.monotonic() - t0) * 1000),
            )
            return {"step_order": order}
        review, tokens = await run_literature_review_agent(db, _project(state))
        _record_step(
            db, state["run_id"], order, "Literature Review Agent", "completed",
            f"Drafted structured review with {len(review.sections)} section(s).",
            {"review_id": review.id}, int((time.monotonic() - t0) * 1000), tokens,
        )
        return {"review_id": review.id, "total_tokens": state.get("total_tokens", 0) + tokens, "step_order": order}

    async def node_quality_reviewer(state: ResearchWorkflowState):
        t0 = time.monotonic()
        order = state.get("step_order", 0) + 1
        review = db.query(LiteratureReview).filter(LiteratureReview.id == state["review_id"]).first() if state.get("review_id") else None
        res = await run_quality_reviewer_agent(db, review, state["project_id"])
        _record_step(
            db, state["run_id"], order, "Quality Reviewer Agent", "completed" if review else "skipped",
            " ".join(res.get("notes", [])),
            res, int((time.monotonic() - t0) * 1000),
        )
        return {"step_order": order}

    async def node_human_gate(state: ResearchWorkflowState):
        order = state.get("step_order", 0) + 1
        _record_step(
            db, state["run_id"], order, "Report Generation Agent", "pending",
            "Awaiting human review and approval before finalizing and exporting research conclusions.",
            {"awaiting_human_approval": True}, 0,
        )
        return {"step_order": order}

    graph = StateGraph(ResearchWorkflowState)
    graph.add_node("topic_analysis", node_topic_analysis)
    graph.add_node("search_strategy", node_search_strategy)
    graph.add_node("paper_retrieval", node_paper_retrieval)
    graph.add_node("paper_screening", node_paper_screening)
    graph.add_node("pdf_processing", node_pdf_processing)
    graph.add_node("summarization", node_summarization)
    graph.add_node("methodology", node_methodology)
    graph.add_node("comparison", node_comparison)
    graph.add_node("gap_discovery", node_gap_discovery)
    graph.add_node("research_questions", node_research_questions)
    graph.add_node("citation_verification", node_citation_verification)
    graph.add_node("literature_review", node_literature_review)
    graph.add_node("quality_reviewer", node_quality_reviewer)
    graph.add_node("human_gate", node_human_gate)

    graph.set_entry_point("topic_analysis")
    graph.add_edge("topic_analysis", "search_strategy")
    graph.add_edge("search_strategy", "paper_retrieval")
    graph.add_conditional_edges(
        "paper_retrieval",
        route_after_retrieval,
        {"no_papers": END, "continue": "paper_screening"},
    )
    graph.add_edge("paper_screening", "pdf_processing")
    graph.add_edge("pdf_processing", "summarization")
    graph.add_edge("summarization", "methodology")
    graph.add_edge("methodology", "comparison")
    graph.add_edge("comparison", "gap_discovery")
    graph.add_edge("gap_discovery", "research_questions")
    graph.add_edge("research_questions", "citation_verification")
    graph.add_edge("citation_verification", "literature_review")
    graph.add_edge("literature_review", "quality_reviewer")
    graph.add_edge("quality_reviewer", "human_gate")
    graph.add_edge("human_gate", END)

    return graph.compile()


async def execute_research_workflow(
    db: Session,
    run: AgentWorkflowRun,
    project: ResearchProject,
    payload: Dict[str, Any],
) -> AgentWorkflowRun:
    run.status = "running"
    run.started_at = datetime.now(timezone.utc)
    db.commit()

    llm_ok = settings.is_llm_configured()
    initial_state: ResearchWorkflowState = {
        "run_id": run.id,
        "project_id": project.id,
        "owner_id": run.owner_id,
        "topic": payload.get("topic") or project.title,
        "domain": payload.get("domain") or project.domain,
        "keywords": payload.get("keywords") or project.keywords or [],
        "sources": payload.get("sources") or ["openalex", "crossref", "arxiv"],
        "year_from": payload.get("year_from") or project.year_from,
        "year_to": payload.get("year_to") or project.year_to,
        "inclusion_criteria": payload.get("inclusion_criteria") or project.inclusion_criteria,
        "max_per_source": int(payload.get("max_per_source", 8)),
        "total_tokens": 0,
        "llm_configured": llm_ok,
        "step_order": 0,
    }

    try:
        compiled = build_research_graph(db)
        final_state = await compiled.ainvoke(initial_state)
        paper_count = final_state.get("paper_count", 0)
        if paper_count == 0:
            run.status = "partial"
            run.error_message = (
                "No academic papers were retrieved or present in this project. "
                "Try broadening your query, checking network connectivity, or uploading PDFs manually."
            )
        elif not llm_ok:
            run.status = "partial"
            run.error_message = (
                "Paper retrieval, screening, indexing, comparison skeleton, and citation metadata checks completed. "
                "Configure GEMINI_API_KEY, GROQ_API_KEY, or OPENROUTER_API_KEY to enable AI summaries, gap discovery, and prose review drafting."
            )
        else:
            run.status = "awaiting_approval"
        run.output_summary = {
            "paper_count": paper_count,
            "llm_configured": llm_ok,
            "review_id": final_state.get("review_id"),
            "total_tokens": final_state.get("total_tokens", 0),
        }
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)
        db.commit()

    db.refresh(run)
    return run
