import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.research_agents import SYSTEM_GUARD
from app.api.deps import get_current_user, get_owned_project
from app.core.database import get_db
from app.core.security import wrap_untrusted_content
from app.integrations.llm.base import extract_json_object
from app.integrations.llm.providers import generate_with_failover
from app.models.analysis import (
    EvidenceRecord,
    LiteratureReview,
    PaperComparison,
    ResearchGapSuggestion,
    ResearchSummary,
    ReviewVersion,
)
from app.models.paper import DocumentChunk, Paper, PaperAuthor, ProjectPaper
from app.models.project import ResearchProject
from app.models.user import User
from app.rag.retriever import hybrid_retrieve, index_paper_abstract_if_needed
from app.utils.activity import log_activity
from app.utils.audit import record_api_usage
from app.utils.text import normalize_title

router = APIRouter(tags=["Model Samples & Research Copilot"])


# 5 Clearly-Labeled Illustrative Model Samples (NEVER mixed with live API claims; source='sample_model')
MODEL_SAMPLES: List[Dict[str, Any]] = [
    {
        "id": "edtech-agentic-courses",
        "title": "Agentic AI for Autonomous Educational Course Generation",
        "domain": "EdTech / Multi-Agent Systems",
        "year_from": 2022,
        "year_to": 2026,
        "keywords": ["multi-agent", "curriculum synthesis", "pedagogy", "rubric evaluation", "adaptive learning"],
        "description": "End-to-end sample studying how cooperating LLM agents plan syllabi, generate assessments, and align content with learning outcomes.",
        "papers": [
            {
                "title": "[Sample Model] Multi-Agent Curriculum Planning with Bloom Taxonomy Alignment",
                "year": 2025,
                "authors": [("Dr. Maya Patel", "Stanford Learning Lab"), ("Liam Chen", "MIT Media Lab")],
                "venue": "Sample EdTech Proceedings",
                "abstract": "Illustrative model record exploring planner, critic, and rubric agents that align generated modules to Bloom cognitive levels. Reports improved structural coherence on synthetic syllabi while noting limited longitudinal learner-outcome testing.",
                "keywords": ["multi-agent", "bloom-taxonomy", "curriculum synthesis"],
                "objective": "Align autonomous course generation stages with measurable Bloom taxonomy objectives.",
                "methodology": "Three-agent planner–drafter–critic pipeline evaluated via human educator rubrics.",
                "datasets": ["Synthetic CS101 Syllabus Set"],
                "models_used": ["Planner-Critic Multi-Agent LLM"],
                "key_findings": ["Improved learning-objective alignment vs single-prompt baselines", "Critique loop reduced duplicate lessons"],
                "limitations": ["No real-classroom longitudinal retention study", "High educator review overhead"],
                "future_work": ["Run semester-long randomized classroom evaluations"],
            },
            {
                "title": "[Sample Model] Automated Quiz & Rubric Synthesis Using Retrieval-Grounded Agents",
                "year": 2024,
                "authors": [("Sofia Alvarez", "ETH Zurich"), ("Liam Chen", "MIT Media Lab")],
                "venue": "Sample AI in Education Journal",
                "abstract": "Illustrative study on grounding automatically generated quizzes and grading rubrics in instructor-provided textbook passages to reduce factual hallucinations and distractor ambiguity.",
                "keywords": ["rubric evaluation", "rag", "assessment"],
                "objective": "Ground generated quiz items and answer keys in source curriculum passages.",
                "methodology": "Hybrid RAG retrieval followed by distractor-quality verification agent.",
                "datasets": ["OpenStax Sample Chapters"],
                "models_used": ["Hybrid RAG + Verifier Agent"],
                "key_findings": ["Citation-grounded items lowered factual error rates", "Structured rubrics improved grading consistency"],
                "limitations": ["Struggles with multi-step quantitative derivations", "English-only source evaluation"],
                "future_work": ["Extend to multilingual courses and STEM symbolic grading"],
            },
            {
                "title": "[Sample Model] Adaptive Scaffolding in AI-Generated Online Courses",
                "year": 2023,
                "authors": [("Dr. Kenji Sato", "University of Tokyo")],
                "venue": "Sample Learning Analytics Workshop",
                "abstract": "Illustrative template evaluating dynamic difficulty adjustment when AI-generated lesson paths respond to simulated learner quiz trajectories and misconception signals.",
                "keywords": ["adaptive learning", "pedagogy", "personalization"],
                "objective": "Adjust lesson sequencing dynamically using learner mastery estimates.",
                "methodology": "Knowledge-tracing simulator coupled with modular content generation prompts.",
                "datasets": ["Simulated Learner Mastery Logs"],
                "models_used": ["Bayesian Knowledge Tracing + LLM"],
                "key_findings": ["Prerequisite checks reduced simulated drop-off", "Concise summaries helped novice learners"],
                "limitations": ["Simulated learners lack motivational variance", "Cold-start difficulty for brand-new courses"],
                "future_work": ["Validate adaptive paths with diverse real student cohorts"],
            },
        ],
        "gaps": [
            {
                "title": "Limited Longitudinal Real-Classroom Outcome Evaluations",
                "category": "empirical",
                "explanation": "Sample papers rely heavily on rubric checks or simulated learners rather than multi-week retention tests in real classrooms.",
                "existing_methods": "Educator rubric audits and simulated knowledge-tracing benchmarks.",
                "literature_limitations": "Short evaluation horizons and synthetic learner assumptions.",
                "contradicting_evidence": "Single-session gains do not always predict final exam transfer.",
                "proposed_direction": "Design controlled semester-long trials measuring retention, engagement, and instructor workload.",
                "confidence_level": "medium",
                "coverage": 0.72,
            },
            {
                "title": "Weak Multilingual & Quantitative STEM Rubric Verification",
                "category": "evaluation",
                "explanation": "Current sample pipelines evaluate mainly English prose and lack symbolic verification for math/physics derivations.",
                "existing_methods": "Text-overlap checks and LLM self-critique prompts.",
                "literature_limitations": "No formal math/code solver loop in grading rubric generation.",
                "contradicting_evidence": "Prompt-only verification occasionally endorses subtle algebra errors.",
                "proposed_direction": "Integrate symbolic solvers and multilingual curriculum benchmarks.",
                "confidence_level": "medium",
                "coverage": 0.65,
            },
        ],
    },
    {
        "id": "clinical-rag-grounding",
        "title": "Hybrid RAG & Citation Grounding for Clinical Decision Support",
        "domain": "Healthcare AI / NLP",
        "year_from": 2022,
        "year_to": 2026,
        "keywords": ["clinical rag", "citation grounding", "hallucination", "medical qa", "evidence synthesis"],
        "description": "Sample benchmark examining how hybrid dense+lexical retrieval and entailment checks improve trustworthiness in clinical QA.",
        "papers": [
            {
                "title": "[Sample Model] Hybrid BM25 and Dense Retrieval Over Clinical Guidelines",
                "year": 2025,
                "authors": [("Dr. Hannah Brooks", "Johns Hopkins AI Lab"), ("Arjun Nair", "Oxford Health Informatics")],
                "venue": "Sample Medical Informatics Review",
                "abstract": "Illustrative model record evaluating fused BM25 + dense vector retrieval over drug-dosing and triage guidelines. Shows exact terminology matching boosts recall for rare drug names.",
                "keywords": ["clinical rag", "hybrid-retrieval", "medical qa"],
                "objective": "Improve recall of exact dosage clauses in clinical guideline retrieval.",
                "methodology": "Reciprocal-rank fusion combining BM25 lexical scoring with dense passage vectors.",
                "datasets": ["Public Guideline Excerpt Benchmark (Sample)"],
                "models_used": ["BM25 + Dense Bi-Encoder"],
                "key_findings": ["Hybrid retrieval outperformed dense-only on rare drug terms", "Chunk overlap preserved dosing caveats"],
                "limitations": ["Does not resolve conflicting guidelines across regions"],
                "future_work": ["Add date-recency weighting and jurisdictional filtering"],
            },
            {
                "title": "[Sample Model] Sentence-Level Claim Entailment for Medical Summaries",
                "year": 2024,
                "authors": [("Dr. Nadia Haddad", "Toronto Health AI")],
                "venue": "Sample Clinical NLP Conference",
                "abstract": "Illustrative study proposing automated entailment checks that label each clinical summary sentence as supported, partially supported, or unsupported relative to cited source snippets.",
                "keywords": ["citation grounding", "hallucination", "evidence synthesis"],
                "objective": "Verify clinical statements individually against cited guideline passages.",
                "methodology": "Natural-language inference verifier paired with page-anchored evidence panels.",
                "datasets": ["Annotated Clinical Summary Set (Sample)"],
                "models_used": ["NLI Verification Pipeline"],
                "key_findings": ["Sentence-level badges improved clinician review speed", "Flagged dosage omissions early"],
                "limitations": ["False positives on paraphrased numerical units"],
                "future_work": ["Combine structured unit parsers with NLI verifiers"],
            },
            {
                "title": "[Sample Model] Clinician Trust Calibration with Uncertainty Indicators",
                "year": 2023,
                "authors": [("Dr. David Kim", "Seoul National MedAI")],
                "venue": "Sample Digital Health Journal",
                "abstract": "Illustrative model assessing how displaying coverage caveats and conflicting evidence impacts clinician over-reliance on AI summaries during triage simulations.",
                "keywords": ["evidence synthesis", "trust-calibration", "clinical rag"],
                "objective": "Reduce automation bias by surfacing source coverage limits.",
                "methodology": "Within-subject simulated triage study comparing plain answers vs evidence-badged answers.",
                "datasets": ["Simulated Triage Vignettes (Sample)"],
                "models_used": ["Evidence-Badged QA UI"],
                "key_findings": ["Explicit caveats reduced unverified acceptance", "Inline source snippets improved auditability"],
                "limitations": ["Longer review time under emergency time pressure"],
                "future_work": ["Evaluate progressive-disclosure evidence cards in real EHR pilots"],
            },
        ],
        "gaps": [
            {
                "title": "Cross-Jurisdiction Guideline Conflict Resolution",
                "category": "methodological",
                "explanation": "Retrieval pipelines rarely reconcile conflicting national clinical guidelines or superseded publication dates.",
                "existing_methods": "Static top-k similarity ranking.",
                "literature_limitations": "Lacks temporal authority weighting and contradiction surfacing.",
                "contradicting_evidence": "Newer updates do not always replace regional formulary guidance.",
                "proposed_direction": "Build temporal + authority-aware reranking with side-by-side conflict badges.",
                "confidence_level": "high",
                "coverage": 0.78,
            }
        ],
    },
    {
        "id": "iot-federated-security",
        "title": "Federated Learning with Differential Privacy in IoT Security",
        "domain": "Cybersecurity / Edge AI",
        "year_from": 2021,
        "year_to": 2026,
        "keywords": ["federated learning", "differential privacy", "iot security", "intrusion detection", "edge ai"],
        "description": "Sample literature template analyzing privacy-utility tradeoffs in decentralized intrusion detection for resource-constrained IoT networks.",
        "papers": [
            {
                "title": "[Sample Model] Lightweight Differentially Private FedAvg for Smart Homes",
                "year": 2025,
                "authors": [("Elena Novak", "TU Munich"), ("Omar Farooq", "KTH Royal Institute")],
                "venue": "Sample IoT Security Symposium",
                "abstract": "Illustrative record analyzing Gaussian gradient clipping in FedAvg for anomaly detection across heterogeneous smart-home gateways with tight RAM budgets.",
                "keywords": ["federated learning", "differential privacy", "iot security"],
                "objective": "Bound client leakage while maintaining intrusion detection recall.",
                "methodology": "DP-FedAvg with adaptive clipping tested across non-IID simulated nodes.",
                "datasets": ["Non-IID IoT Telemetry Fixture (Sample)"],
                "models_used": ["DP-FedAvg + Compact MLP"],
                "key_findings": ["Adaptive clipping preserved recall under tight epsilon budgets", "Low memory footprint suited edge routers"],
                "limitations": ["Drops accuracy on rare zero-day traffic classes"],
                "future_work": ["Combine federated clustering with rare-class oversampling"],
            },
            {
                "title": "[Sample Model] Byzantine-Robust Aggregation Against Poisoned IoT Nodes",
                "year": 2024,
                "authors": [("Marco Rossi", "Politecnico di Milano"), ("Elena Novak", "TU Munich")],
                "venue": "Sample Distributed Security Review",
                "abstract": "Illustrative study comparing coordinate-wise median and norm-bounded aggregation when compromised edge devices inject poisoned model updates.",
                "keywords": ["intrusion detection", "federated learning", "edge ai"],
                "objective": "Defend global intrusion models from compromised edge clients.",
                "methodology": "Simulated label-flipping and backdoor attacks under multiple aggregation rules.",
                "datasets": ["Edge Attack Trace Fixture (Sample)"],
                "models_used": ["Trimmed-Mean FedAvg"],
                "key_findings": ["Norm clipping blunted scaling attacks", "Median aggregation degraded slower under 20% malicious clients"],
                "limitations": ["Hard to distinguish genuine novel attack traffic from malicious updates"],
                "future_work": ["Design personalized local calibration layers"],
            },
            {
                "title": "[Sample Model] Energy & Latency Profiling of On-Device Intrusion Classifiers",
                "year": 2023,
                "authors": [("Priya Deshmukh", "IISc Bangalore")],
                "venue": "Sample Embedded ML Workshop",
                "abstract": "Illustrative benchmark measuring quantization overhead and battery drain across INT8 neural classifiers executing on microcontrollers.",
                "keywords": ["edge ai", "iot security", "intrusion detection"],
                "objective": "Quantify energy and latency constraints for continuous IoT inference.",
                "methodology": "Post-training INT8 quantization profiled on ARM Cortex-class hardware.",
                "datasets": ["Embedded Power Trace Fixture (Sample)"],
                "models_used": ["INT8 Quantized CNN"],
                "key_findings": ["INT8 cut memory usage by ~3.5x", "Batching reduced radio wakeups"],
                "limitations": ["Hardware diversity prevents one-size-fits-all thresholds"],
                "future_work": ["Explore hardware-aware neural architecture search"],
            },
        ],
        "gaps": [
            {
                "title": "Distinguishing Zero-Day Anomalies from Poisoned Updates",
                "category": "theoretical",
                "explanation": "Robust aggregators may discard legitimate rare attack signatures sent by only one subnet.",
                "existing_methods": "Norm clipping and coordinate median filtering.",
                "literature_limitations": "Conflates non-IID rare events with adversarial poisoning.",
                "contradicting_evidence": "Strict clipping lowers false-poisoning impact but misses novel attacks.",
                "proposed_direction": "Evaluate hybrid global-plus-local anomaly scoring with human SOC triage.",
                "confidence_level": "medium",
                "coverage": 0.7,
            }
        ],
    },
    {
        "id": "llm-code-vulnerability",
        "title": "Large Language Models for Automated Code Review & Vulnerability Detection",
        "domain": "Software Engineering / AI",
        "year_from": 2022,
        "year_to": 2026,
        "keywords": ["code review", "vulnerability detection", "static analysis", "llm agents", "security"],
        "description": "Sample synthesis comparing pure LLM reviewers against hybrid AST/static-analysis-guided agent pipelines on pull requests.",
        "papers": [
            {
                "title": "[Sample Model] Hybrid Static-Analysis and LLM Agents for Pull Request Security",
                "year": 2025,
                "authors": [("Rachel Greenwald", "CMU CyLab"), ("Vikram Rao", "IIT Bombay")],
                "venue": "Sample Software Security Conference",
                "abstract": "Illustrative record pairing deterministic AST/taint analyzers with an LLM patch-explainer agent to cut false positives in automated security code reviews.",
                "keywords": ["static analysis", "vulnerability detection", "llm agents"],
                "objective": "Reduce false-positive noise in automated PR security comments.",
                "methodology": "Rule-based taint scan feeding scoped diff context to an LLM reviewer agent.",
                "datasets": ["Synthetic Vulnerable PR Corpus (Sample)"],
                "models_used": ["AST Taint Analyzer + LLM Agent"],
                "key_findings": ["Hybrid filtering eliminated common boilerplate false alarms", "Developers preferred diff-anchored fixes"],
                "limitations": ["Misses multi-file business-logic authorization flaws"],
                "future_work": ["Incorporate repository-wide call-graph retrieval"],
            },
            {
                "title": "[Sample Model] Prompt-Injection Risks in Automated Repository Reviewers",
                "year": 2024,
                "authors": [("Vikram Rao", "IIT Bombay")],
                "venue": "Sample AI AppSec Workshop",
                "abstract": "Illustrative assessment demonstrating how adversarial comments inside untrusted pull requests can steer LLM reviewers to suppress real vulnerability warnings.",
                "keywords": ["security", "code review", "llm agents"],
                "objective": "Evaluate robustness of code-review agents against untrusted PR text.",
                "methodology": "Red-team test suite embedding instruction-like strings inside comments/docstrings.",
                "datasets": ["Red-Team Diff Fixture (Sample)"],
                "models_used": ["Sandboxed Reviewer Prompt"],
                "key_findings": ["Delimiter isolation blocked direct overrides", "Output schema checks caught missing fields"],
                "limitations": ["Subtle semantic social engineering remains hard to detect"],
                "future_work": ["Pair LLM verdict with mandatory deterministic policy gates"],
            },
            {
                "title": "[Sample Model] Evaluating Developer Acceptance of AI Review Suggestions",
                "year": 2023,
                "authors": [("Claire Dubois", "INRIA")],
                "venue": "Sample Empirical SE Journal",
                "abstract": "Illustrative study analyzing patch verbosity, rationale clarity, and citation of CWE rules as predictors of whether engineers merge AI-suggested fixes.",
                "keywords": ["code review", "vulnerability detection", "security"],
                "objective": "Identify factors driving actionable AI code-review adoption.",
                "methodology": "Survey and diff-acceptance tracking across sample student repositories.",
                "datasets": ["Student Repo PR Fixture (Sample)"],
                "models_used": ["CWE-Grounded Suggester"],
                "key_findings": ["Short single-hunk diffs had highest acceptance", "CWE links raised developer trust"],
                "limitations": ["Small academic cohort vs enterprise monorepos"],
                "future_work": ["Study long-term maintenance cost of merged AI patches"],
            },
        ],
        "gaps": [
            {
                "title": "Multi-File Authorization & Business-Logic Vulnerability Coverage",
                "category": "contextual",
                "explanation": "Diff-scoped reviewers catch syntax-level injection bugs but miss cross-service access-control flaws.",
                "existing_methods": "Single-file AST scanning + PR hunk prompts.",
                "literature_limitations": "Context window lacks full call-graph and route-permission mapping.",
                "contradicting_evidence": "Sending whole repositories degrades precision and inflates token cost.",
                "proposed_direction": "Combine call-graph RAG retrieval with targeted invariant verification.",
                "confidence_level": "medium",
                "coverage": 0.69,
            }
        ],
    },
    {
        "id": "climate-solar-transformers",
        "title": "Transformer Architectures for Solar Energy & Grid Demand Forecasting",
        "domain": "Climate Tech / Time Series",
        "year_from": 2022,
        "year_to": 2026,
        "keywords": ["solar forecasting", "transformers", "grid demand", "time series", "uncertainty"],
        "description": "Sample template comparing PatchTST/temporal transformers against gradient-boosted baselines for short-horizon renewable grid balancing.",
        "papers": [
            {
                "title": "[Sample Model] Weather-Conditioned Patch Transformers for Intra-Day Irradiance",
                "year": 2025,
                "authors": [("Dr. Mateo Silva", "USP Energy Lab"), ("Ananya Kulkarni", "IIT Madras")],
                "venue": "Sample Clean Energy ML Journal",
                "abstract": "Illustrative record evaluating multivariate patch transformers fusing satellite cloud-motion features with rooftop PV telemetry for 6-hour forecasts.",
                "keywords": ["solar forecasting", "transformers", "time series"],
                "objective": "Reduce ramp-rate error during abrupt cloud-cover transitions.",
                "methodology": "Channel-independent patch transformer with exogenous weather tokens.",
                "datasets": ["Multi-Site PV Telemetry Fixture (Sample)"],
                "models_used": ["Weather-PatchTST"],
                "key_findings": ["Improved RMSE on sudden cloud-ramp intervals", "Fast inference suited 5-minute dispatch"],
                "limitations": ["Sensitivity to missing weather-station feeds"],
                "future_work": ["Test robust imputation for intermittent rural sensors"],
            },
            {
                "title": "[Sample Model] Probabilistic Quantile Forecasting for Battery Dispatch",
                "year": 2024,
                "authors": [("Ananya Kulkarni", "IIT Madras")],
                "venue": "Sample Smart Grid Workshop",
                "abstract": "Illustrative study comparing point forecasts against calibrated prediction intervals for minimizing battery curtailment penalties.",
                "keywords": ["uncertainty", "grid demand", "solar forecasting"],
                "objective": "Provide calibrated uncertainty bands for microgrid storage scheduling.",
                "methodology": "Conformalized quantile regression wrapped around temporal encoders.",
                "datasets": ["Microgrid Load Fixture (Sample)"],
                "models_used": ["Conformal Quantile Transformer"],
                "key_findings": ["Lower curtailment cost than point-estimate dispatch", "Reliable empirical coverage"],
                "limitations": ["Coverage drifts during extreme seasonal anomalies"],
                "future_work": ["Evaluate online adaptive conformal updates"],
            },
            {
                "title": "[Sample Model] Do Transformers Always Beat Gradient Boosting on Grid Load?",
                "year": 2023,
                "authors": [("Dr. Lukas Weber", "ETH Energy Systems")],
                "venue": "Sample Time Series Benchmark",
                "abstract": "Illustrative ablation contrasting tuned LightGBM lag features against deep transformers across small and medium utility load datasets.",
                "keywords": ["grid demand", "time series", "transformers"],
                "objective": "Clarify data-size regimes where deep transformers outperform GBDTs.",
                "methodology": "Rolling-origin cross-validation comparing compute cost, MAE, and calibration.",
                "datasets": ["Regional Utility Load Fixture (Sample)"],
                "models_used": ["LightGBM vs Vanilla Transformer"],
                "key_findings": ["GBDTs remained competitive on small tabular load series", "Transformers excelled with multi-sensor weather fusion"],
                "limitations": ["Hyperparameter budgets differed across baselines"],
                "future_work": ["Standardize compute-matched renewable forecasting benchmarks"],
            },
        ],
        "gaps": [
            {
                "title": "Robust Forecast Calibration Under Extreme Weather Shifts",
                "category": "evaluation",
                "explanation": "Prediction intervals calibrated on historical seasons under-cover during heatwaves or sudden monsoon storms.",
                "existing_methods": "Static conformal quantile calibration.",
                "literature_limitations": "Assumes exchangeability broken by climate extremes.",
                "contradicting_evidence": "Wider global intervals hurt routine battery dispatch efficiency.",
                "proposed_direction": "Design regime-switching adaptive conformal calibration conditioned on weather volatility.",
                "confidence_level": "medium",
                "coverage": 0.74,
            }
        ],
    },
]


@router.get("/samples")
def list_model_samples():
    """Return 5 clearly-labeled illustrative Model Sample research templates."""
    return [
        {
            "id": s["id"],
            "title": s["title"],
            "domain": s["domain"],
            "year_from": s["year_from"],
            "year_to": s["year_to"],
            "keywords": s["keywords"],
            "description": s["description"],
            "paper_count": len(s["papers"]),
            "gap_count": len(s["gaps"]),
            "label": "Illustrative Model Sample",
        }
        for s in MODEL_SAMPLES
    ]


@router.post("/samples/{sample_id}/load", status_code=status.HTTP_201_CREATED)
async def load_model_sample(
    sample_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a clearly-labeled sample project populated with structured illustrative papers,
    summaries, comparison matrix, gap suggestions, review draft, and RAG chunks so users can
    explore every feature end-to-end instantly. All records use source='sample_model'.
    """
    tpl = next((s for s in MODEL_SAMPLES if s["id"] == sample_id), None)
    if not tpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sample template not found.")

    project = ResearchProject(
        owner_id=user.id,
        title=f"[Sample] {tpl['title']}",
        description=f"ILLUSTRATIVE MODEL SAMPLE — {tpl['description']} Run live search in Workspace to replace or supplement with live OpenAlex/Crossref/arXiv papers.",
        domain=tpl["domain"],
        year_from=tpl["year_from"],
        year_to=tpl["year_to"],
        keywords=tpl["keywords"],
        inclusion_criteria="Sample model template fixture for instant workspace exploration.",
    )
    db.add(project)
    db.flush()

    created_papers: List[Paper] = []
    matrix_rows: List[Dict[str, Any]] = []
    for pdata in tpl["papers"]:
        p = Paper(
            owner_id=user.id,
            title=pdata["title"],
            normalized_title=normalize_title(pdata["title"]),
            abstract=pdata["abstract"],
            publication_year=pdata["year"],
            venue=pdata["venue"],
            source="sample_model",
            is_open_access=True,
            has_full_text=False,
            record_type="metadata",
            keywords=pdata["keywords"],
            raw_metadata={"sample_template_id": sample_id, "illustrative": True},
        )
        db.add(p)
        db.flush()
        for pos, (name, aff) in enumerate(pdata["authors"]):
            db.add(PaperAuthor(paper_id=p.id, name=name, affiliation=aff, position=pos))
        db.add(ProjectPaper(project_id=project.id, paper_id=p.id, reading_status="reviewed", screening_status="included", relevance_score=0.92))
        db.add(
            ResearchSummary(
                project_id=project.id,
                paper_id=p.id,
                objective=pdata["objective"],
                methodology=pdata["methodology"],
                datasets=pdata["datasets"],
                models_used=pdata["models_used"],
                key_findings=pdata["key_findings"],
                limitations=pdata["limitations"],
                contributions=[pdata["objective"]],
                future_work=pdata["future_work"],
                evidence_basis="sample_model_template",
                generated_by="sample-fixture",
            )
        )
        matrix_rows.append(
            {
                "paper_id": p.id,
                "paper_title": p.title,
                "year": p.publication_year,
                "source": "sample_model",
                "evidence_basis": "sample_model_template",
                "objective": pdata["objective"],
                "methodology": pdata["methodology"],
                "datasets": ", ".join(pdata["datasets"]),
                "models": ", ".join(pdata["models_used"]),
                "key_findings": "; ".join(pdata["key_findings"]),
                "limitations": "; ".join(pdata["limitations"]),
                "future_work": "; ".join(pdata["future_work"]),
            }
        )
        created_papers.append(p)

    db.add(
        PaperComparison(
            project_id=project.id,
            title=f"[Sample] Comparison Matrix — {tpl['domain']}",
            paper_ids=[p.id for p in created_papers],
            criteria=["objective", "methodology", "datasets", "models", "key_findings", "limitations", "future_work"],
            matrix_rows=matrix_rows,
            synthesis_notes="Illustrative side-by-side matrix created from the selected Model Sample. Run live academic search + Comparison Agent for real literature.",
            generated_by="sample-fixture",
        )
    )

    for gdata in tpl["gaps"]:
        gap = ResearchGapSuggestion(
            project_id=project.id,
            title=gdata["title"],
            category=gdata["category"],
            explanation=gdata["explanation"],
            existing_methods=gdata["existing_methods"],
            literature_limitations=gdata["literature_limitations"],
            contradicting_evidence=gdata["contradicting_evidence"],
            proposed_direction=gdata["proposed_direction"],
            supporting_paper_ids=[p.id for p in created_papers[:2]],
            confidence_level=gdata["confidence_level"],
            evidence_coverage_score=gdata["coverage"],
            coverage_caveat="ILLUSTRATIVE MODEL SAMPLE — not a live scholarly finding. Run live search and Gap Discovery Agent for real literature coverage.",
            review_status="suggested",
            generated_by="sample-fixture",
        )
        db.add(gap)
        db.flush()
        for p in created_papers[:2]:
            db.add(
                EvidenceRecord(
                    project_id=project.id,
                    paper_id=p.id,
                    gap_id=gap.id,
                    claim_text=gap.title,
                    excerpt=(p.abstract or "")[:400],
                    section_title="Sample Abstract",
                    support_label="supporting",
                    similarity_score=0.81,
                )
            )

    sections = [
        {
            "id": "sec-intro",
            "heading": "1. Introduction (Illustrative Sample)",
            "content": f"This sample draft illustrates a structured literature review on '{tpl['title']}'. Replace with live OpenAlex, Crossref, and arXiv papers via Workspace before using for real academic work.",
            "cited_paper_ids": [p.id for p in created_papers[:2]],
        },
        {
            "id": "sec-synthesis",
            "heading": "2. Thematic Synthesis",
            "content": " ".join(f"{p.title}: {p.abstract}" for p in created_papers),
            "cited_paper_ids": [p.id for p in created_papers],
        },
        {
            "id": "sec-gaps",
            "heading": "3. Suggested Research Directions",
            "content": " ".join(f"[{g['category'].title()}] {g['title']}: {g['proposed_direction']}" for g in tpl["gaps"]),
            "cited_paper_ids": [p.id for p in created_papers[:2]],
        },
    ]
    rev = LiteratureReview(
        project_id=project.id,
        title=f"[Sample] Literature Review: {tpl['title']}",
        sections=sections,
        research_questions=[f"How can future work address '{g['title']}' in {tpl['domain']}?" for g in tpl["gaps"]],
        research_objectives=[g["proposed_direction"] for g in tpl["gaps"]],
        quality_notes=["Illustrative sample template loaded. Verify against live academic APIs before publication."],
        citation_style="APA",
        version_number=1,
        human_approved=False,
    )
    db.add(rev)
    db.flush()
    db.add(ReviewVersion(review_id=rev.id, version_number=1, note="Loaded from Model Sample template", sections_snapshot=sections))
    db.commit()
    db.refresh(project)

    for p in created_papers:
        try:
            await index_paper_abstract_if_needed(db, p)
        except Exception:
            db.rollback()

    log_activity(
        db,
        user_id=user.id,
        project_id=project.id,
        action="sample_loaded",
        entity_type="project",
        entity_id=project.id,
        message=f"Loaded illustrative Model Sample '{tpl['title']}' ({len(created_papers)} sample papers).",
    )
    return {"project_id": project.id, "title": project.title, "sample_papers": len(created_papers)}


class CopilotAskRequest(BaseModel):
    project_id: Optional[str] = None
    question: str = Field(min_length=3, max_length=1200)
    top_k: int = Field(default=6, ge=1, le=12)


@router.post("/copilot/ask")
async def ask_research_copilot(
    payload: CopilotAskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Answer any research question strictly grounded in retrieved RAG evidence from the user's real papers."""
    if payload.project_id:
        get_owned_project(db, payload.project_id, user)

    chunks, emb_provider = await hybrid_retrieve(
        db,
        owner_id=user.id,
        query=payload.question,
        project_id=payload.project_id,
        top_k=payload.top_k,
        hybrid=True,
    )
    if not chunks:
        return {
            "answer": "I could not find any indexed papers or PDF passages in this project yet. Search academic APIs, upload a PDF, or load one of the 5 Model Samples first.",
            "sources": [],
            "provider": "none",
            "model": "none",
            "embedding_provider": emb_provider,
        }

    context_block = "\n\n".join(
        f"[{i+1}] Paper: {c['paper_title']} | Section: {c['section_title'] or 'Abstract'} | Page: {c['page_number'] or 'N/A'}\n{c['content'][:600]}"
        for i, c in enumerate(chunks)
    )
    prompt = (
        "Answer the user's research question strictly using the numbered evidence passages below. "
        "Cite passages inline like [1], [2]. If the evidence does not fully answer the question, explicitly say what is missing. "
        "Never fabricate papers, statistics, or citations.\n\n"
        f"Question: {payload.question}\n\n"
        f"{wrap_untrusted_content(context_block, 'copilot_rag')}"
    )
    t0 = time.monotonic()
    resp, _attempts, used_fb = await generate_with_failover(
        prompt,
        system_prompt=SYSTEM_GUARD,
        task="default",
        temperature=0.25,
        max_tokens=1100,
        json_mode=False,
    )
    record_api_usage(
        db,
        provider=resp.provider,
        model_name=resp.model,
        operation="copilot_qa",
        prompt_tokens=resp.prompt_tokens,
        completion_tokens=resp.completion_tokens,
        total_tokens=resp.total_tokens,
        latency_ms=int((time.monotonic() - t0) * 1000),
        status="fallback" if used_fb else "success",
        user_id=user.id,
        project_id=payload.project_id,
    )
    return {
        "answer": resp.content.strip(),
        "sources": [
            {
                "index": i + 1,
                "paper_id": c["paper_id"],
                "paper_title": c["paper_title"],
                "page_number": c["page_number"],
                "section_title": c["section_title"],
                "excerpt": c["content"][:280],
                "score": c["combined_score"],
            }
            for i, c in enumerate(chunks)
        ],
        "provider": resp.provider,
        "model": resp.model,
        "used_fallback": used_fb,
        "embedding_provider": emb_provider,
    }


@router.post("/papers/{paper_id}/summarize")
async def summarize_single_paper(
    paper_id: str,
    project_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """One-click AI structured summary for any individual paper."""
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == user.id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")

    link = db.query(ProjectPaper).filter(ProjectPaper.paper_id == paper.id).first()
    target_project_id = project_id or (link.project_id if link else None)
    if not target_project_id:
        proj = db.query(ResearchProject).filter(ResearchProject.owner_id == user.id).first()
        if not proj:
            raise HTTPException(status_code=400, detail="Create or link a project before summarizing.")
        target_project_id = proj.id

    source_text = paper.abstract or paper.title
    prompt = (
        "Summarize this academic paper strictly from the provided text. "
        "Return strict JSON with keys: objective (string), methodology (string), datasets (array of strings), "
        "models_used (array of strings), key_findings (array of strings), limitations (array of strings), "
        "contributions (array of strings), future_work (array of strings).\n\n"
        f"Title: {paper.title}\nYear: {paper.publication_year or 'Unknown'}\n"
        f"{wrap_untrusted_content(source_text[:4500], paper.id[:8])}"
    )
    t0 = time.monotonic()
    resp, _attempts, used_fb = await generate_with_failover(
        prompt, system_prompt=SYSTEM_GUARD, task="summary", temperature=0.2, max_tokens=1100, json_mode=True
    )
    record_api_usage(
        db,
        provider=resp.provider,
        model_name=resp.model,
        operation="paper_summarize",
        prompt_tokens=resp.prompt_tokens,
        completion_tokens=resp.completion_tokens,
        total_tokens=resp.total_tokens,
        latency_ms=int((time.monotonic() - t0) * 1000),
        status="fallback" if used_fb else "success",
        user_id=user.id,
        project_id=target_project_id,
    )
    data = extract_json_object(resp.content)
    existing = (
        db.query(ResearchSummary)
        .filter(ResearchSummary.project_id == target_project_id, ResearchSummary.paper_id == paper.id)
        .first()
    )
    if not existing:
        existing = ResearchSummary(project_id=target_project_id, paper_id=paper.id)
        db.add(existing)
    existing.objective = str(data.get("objective") or "Not stated in available text")
    existing.methodology = str(data.get("methodology") or "Not stated in available text")
    existing.datasets = [str(x) for x in (data.get("datasets") or [])][:8]
    existing.models_used = [str(x) for x in (data.get("models_used") or [])][:8]
    existing.key_findings = [str(x) for x in (data.get("key_findings") or [])][:8]
    existing.limitations = [str(x) for x in (data.get("limitations") or [])][:8]
    existing.contributions = [str(x) for x in (data.get("contributions") or [])][:6]
    existing.future_work = [str(x) for x in (data.get("future_work") or [])][:6]
    existing.evidence_basis = "full_text" if paper.has_full_text else "metadata_abstract"
    existing.generated_by = f"{resp.provider}:{resp.model}"
    db.commit()
    db.refresh(existing)
    return {
        "id": existing.id,
        "objective": existing.objective,
        "methodology": existing.methodology,
        "datasets": existing.datasets,
        "models_used": existing.models_used,
        "key_findings": existing.key_findings,
        "limitations": existing.limitations,
        "contributions": existing.contributions,
        "future_work": existing.future_work,
        "generated_by": existing.generated_by,
    }


@router.post("/papers/{paper_id}/generate-abstract")
async def generate_paper_abstract(
    paper_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Generate a transparent AI-synthesized abstract strictly from the paper's extracted PDF chunks
    (preferred) or available metadata (title, authors, venue, year, keywords, summary).
    Explicitly flags the abstract as AI-synthesized in `raw_metadata`.
    """
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == user.id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.paper_id == paper.id)
        .order_by(DocumentChunk.chunk_index.asc())
        .limit(8)
        .all()
    )
    summary = db.query(ResearchSummary).filter(ResearchSummary.paper_id == paper.id).first()

    if chunks:
        basis = "full_text_chunks"
        source_material = "\n\n".join(c.content[:700] for c in chunks)
        caveat = "AI-synthesized abstract generated from extracted PDF text."
    elif summary and (summary.objective or summary.methodology or summary.key_findings):
        basis = "structured_summary"
        source_material = (
            f"Objective: {summary.objective or ''}\n"
            f"Methodology: {summary.methodology or ''}\n"
            f"Findings: {'; '.join(summary.key_findings or [])}\n"
            f"Limitations: {'; '.join(summary.limitations or [])}"
        )
        caveat = "AI-synthesized abstract drafted from the paper's structured summary."
    else:
        basis = "metadata_only"
        authors_str = ", ".join(a.name for a in paper.authors[:6]) or "Unlisted"
        source_material = (
            f"Title: {paper.title}\nAuthors: {authors_str}\nYear: {paper.publication_year or 'Unknown'}\n"
            f"Venue: {paper.venue or 'Unlisted'}\nKeywords: {', '.join(paper.keywords or [])}"
        )
        caveat = "Provisional AI-synthesized scope abstract drafted from metadata only (no publisher abstract or PDF text available). Do not treat as exact author findings."

    prompt = (
        "Write a concise, clear, academic abstract (110-160 words, plain prose, no markdown headings) "
        "strictly grounded in the provided paper content/metadata. "
        "NEVER invent experimental accuracy numbers, datasets, or sample sizes that are not explicitly present in the source.\n\n"
        f"{wrap_untrusted_content(source_material[:5500], paper.id[:8])}"
    )
    t0 = time.monotonic()
    resp, _attempts, used_fb = await generate_with_failover(
        prompt,
        system_prompt=SYSTEM_GUARD,
        task="summary",
        temperature=0.25,
        max_tokens=450,
        json_mode=False,
    )
    record_api_usage(
        db,
        provider=resp.provider,
        model_name=resp.model,
        operation="generate_abstract",
        prompt_tokens=resp.prompt_tokens,
        completion_tokens=resp.completion_tokens,
        total_tokens=resp.total_tokens,
        latency_ms=int((time.monotonic() - t0) * 1000),
        status="fallback" if used_fb else "success",
        user_id=user.id,
    )

    generated = resp.content.strip()
    paper.abstract = generated
    meta = dict(paper.raw_metadata or {})
    meta["ai_generated_abstract"] = True
    meta["ai_abstract_basis"] = basis
    meta["ai_abstract_caveat"] = caveat
    meta["ai_abstract_model"] = f"{resp.provider}:{resp.model}"
    paper.raw_metadata = meta
    db.commit()
    db.refresh(paper)

    # Index newly generated abstract so RAG / Copilot can retrieve it too!
    try:
        await index_paper_abstract_if_needed(db, paper)
    except Exception:
        pass

    return {
        "paper_id": paper.id,
        "abstract": paper.abstract,
        "basis": basis,
        "caveat": caveat,
        "generated_by": f"{resp.provider}:{resp.model}",
    }
