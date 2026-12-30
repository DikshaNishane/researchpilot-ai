import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Bot,
  CheckCircle2,
  Clock,
  FileUp,
  History,
  Loader2,
  Play,
  Search,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import { formatRelativeTime } from "@/lib/utils";
import type { EvidenceChunk, LiteratureReview, Paper, ResearchGap, SearchHistoryItem, WorkflowRun } from "@/types/api";

const ALL_SOURCES = ["openalex", "crossref", "arxiv", "semanticscholar"];

export function WorkspacePage() {
  const { activeProject, activeProjectId, refreshProjects } = useProject();
  const queryClient = useQueryClient();

  const [topic, setTopic] = useState("");
  const [domain, setDomain] = useState("");
  const [keywords, setKeywords] = useState("");
  const [yearFrom, setYearFrom] = useState("2020");
  const [yearTo, setYearTo] = useState("2026");
  const [sources, setSources] = useState<string[]>(["openalex", "crossref", "arxiv"]);
  const [inclusionCriteria, setInclusionCriteria] = useState("");
  const [ragQuery, setRagQuery] = useState("");
  const [ragResults, setRagResults] = useState<EvidenceChunk[]>([]);
  const [ragNote, setRagNote] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [elapsedSec, setElapsedSec] = useState(0);

  // Sync form inputs whenever the user switches or creates a project
  useEffect(() => {
    if (activeProject) {
      setTopic(activeProject.title || "");
      setDomain(activeProject.domain || "");
      setKeywords((activeProject.keywords || []).join(", "));
      setYearFrom(String(activeProject.year_from || 2020));
      setYearTo(String(activeProject.year_to || 2026));
      setInclusionCriteria(activeProject.inclusion_criteria || "");
      setStatusMsg(null);
      setErrorMsg(null);
      setRagResults([]);
    }
  }, [activeProject?.id]);

  const { data: runs = [] } = useQuery({
    queryKey: ["workflows", activeProjectId],
    queryFn: async () => (await api.get<WorkflowRun[]>(`/projects/${activeProjectId}/workflows`)).data,
    enabled: Boolean(activeProjectId),
    refetchInterval: (query) => {
      const list = query.state.data || [];
      return list.some((r) => r.status === "queued" || r.status === "running") ? 2000 : false;
    },
  });

  const { data: papers = [] } = useQuery({
    queryKey: ["papers", activeProjectId],
    queryFn: async () => (await api.get<Paper[]>("/papers", { params: { project_id: activeProjectId } })).data,
    enabled: Boolean(activeProjectId),
  });

  const { data: gaps = [] } = useQuery({
    queryKey: ["gaps", activeProjectId],
    queryFn: async () => (await api.get<ResearchGap[]>(`/projects/${activeProjectId}/gaps`)).data,
    enabled: Boolean(activeProjectId),
  });

  const { data: reviews = [] } = useQuery({
    queryKey: ["reviews", activeProjectId],
    queryFn: async () => (await api.get<LiteratureReview[]>(`/projects/${activeProjectId}/reviews`)).data,
    enabled: Boolean(activeProjectId),
  });

  const { data: history = [] } = useQuery({
    queryKey: ["search-history", activeProjectId],
    queryFn: async () => (await api.get<SearchHistoryItem[]>(`/projects/${activeProjectId}/search-history`)).data,
    enabled: Boolean(activeProjectId),
  });

  const toggleSource = (s: string) =>
    setSources((prev) => (prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]));

  const refreshProjectData = () => {
    refreshProjects();
    queryClient.invalidateQueries({ queryKey: ["workflows", activeProjectId] });
    queryClient.invalidateQueries({ queryKey: ["papers", activeProjectId] });
    queryClient.invalidateQueries({ queryKey: ["papers"] });
    queryClient.invalidateQueries({ queryKey: ["gaps", activeProjectId] });
    queryClient.invalidateQueries({ queryKey: ["comparisons", activeProjectId] });
    queryClient.invalidateQueries({ queryKey: ["reviews", activeProjectId] });
    queryClient.invalidateQueries({ queryKey: ["search-history", activeProjectId] });
    queryClient.invalidateQueries({ queryKey: ["knowledge-graph"] });
    queryClient.invalidateQueries({ queryKey: ["analytics"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const searchMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post("/papers/search", {
          project_id: activeProjectId,
          query: topic.trim() || activeProject?.title,
          sources,
          year_from: yearFrom ? Number(yearFrom) : undefined,
          year_to: yearTo ? Number(yearTo) : undefined,
          max_per_source: 8,
          auto_save: true,
        })
      ).data,
    onSuccess: (res) => {
      setErrorMsg(null);
      const errKeys = Object.keys(res.source_errors || {});
      setStatusMsg(
        `Retrieved ${res.total_found} unique paper(s) (${res.total_saved} new, ${res.deduplicated_count} deduplicated).` +
          (errKeys.length ? ` Partial notices: ${errKeys.join(", ")}.` : "")
      );
      refreshProjectData();
    },
    onError: (err) => setErrorMsg(getApiErrorMessage(err)),
  });

  const workflowMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<WorkflowRun>(`/projects/${activeProjectId}/workflows/run`, {
          topic: topic.trim() || activeProject?.title,
          domain: domain.trim() || undefined,
          keywords: keywords.split(",").map((k) => k.trim()).filter(Boolean),
          sources,
          year_from: yearFrom ? Number(yearFrom) : undefined,
          year_to: yearTo ? Number(yearTo) : undefined,
          inclusion_criteria: inclusionCriteria.trim() || undefined,
          max_per_source: 8,
        })
      ).data,
    onSuccess: (run) => {
      setErrorMsg(null);
      setStatusMsg(`Pipeline finished (${run.status})! See your real synthesized results below.`);
      refreshProjectData();
    },
    onError: (err) => setErrorMsg(getApiErrorMessage(err)),
  });

  // Live elapsed timer while running
  useEffect(() => {
    if (!workflowMutation.isPending) {
      setElapsedSec(0);
      return;
    }
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [workflowMutation.isPending]);

  const gapMutation = useMutation({
    mutationFn: async () => (await api.post<ResearchGap[]>("/gaps/analyze", { project_id: activeProjectId })).data,
    onSuccess: (created) => {
      setErrorMsg(null);
      setStatusMsg(`Generated ${created.length} evidence-backed research gap suggestion(s)!`);
      refreshProjectData();
    },
    onError: (err) => setErrorMsg(getApiErrorMessage(err)),
  });

  const approveRunMutation = useMutation({
    mutationFn: async (runId: string) => (await api.post(`/workflows/${runId}/approve`)).data,
    onSuccess: () => {
      refreshProjectData();
      setStatusMsg("Workflow conclusions approved for final report export.");
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      if (activeProjectId) fd.append("project_id", activeProjectId);
      return (await api.post("/papers/upload", fd)).data;
    },
    onSuccess: (res) => {
      setErrorMsg(null);
      setStatusMsg(
        res.duplicate
          ? `Duplicate PDF detected: "${res.document.original_filename}" linked to project.`
          : `Extracted "${res.document.original_filename}" (${res.document.page_count} pages, ${res.document.word_count} words).`
      );
      refreshProjectData();
    },
    onError: (err) => setErrorMsg(getApiErrorMessage(err)),
  });

  const ragMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<{ results: EvidenceChunk[]; note?: string | null }>("/rag/search", {
          query: ragQuery,
          project_id: activeProjectId,
          top_k: 6,
          hybrid: true,
        })
      ).data,
    onSuccess: (res) => {
      setRagResults(res.results);
      setRagNote(res.note || null);
    },
    onError: (err) => setErrorMsg(getApiErrorMessage(err)),
  });

  if (!activeProjectId || !activeProject) {
    return (
      <PageTransition>
        <EmptyState
          icon={<Search className="h-6 w-6" />}
          title="Select or create a research project"
          description="Create your own project or load one of the 5 Model Samples to start exploring."
          action={
            <div className="flex gap-2">
              <Link to="/samples"><Button variant="secondary">Browse 5 Model Samples</Button></Link>
              <Link to="/dashboard"><Button variant="outline">Go to Dashboard</Button></Link>
            </div>
          }
        />
      </PageTransition>
    );
  }

  const latestRun = runs[0];
  const latestReview = reviews[0];
  const summariesCount = papers.filter((p) => Boolean(p.latest_summary)).length;
  const reviewWords = latestReview
    ? latestReview.sections.reduce((acc, s) => acc + (s.content || "").split(/\s+/).filter(Boolean).length, 0)
    : 0;

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Research Workspace</h1>
          <p className="mt-1 text-sm text-slate-500">
            Active Project: <strong className="text-navy-900">{activeProject.title}</strong>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/samples"><Button size="sm" variant="outline">Switch to Sample</Button></Link>
          <Badge variant="navy">{papers.length} papers · {gaps.length} gaps</Badge>
        </div>
      </div>

      {/* Live Running Progress Banner */}
      {workflowMutation.isPending && (
        <div className="flex items-center justify-between gap-3 rounded-2xl border border-blue-200 bg-blue-50 px-5 py-4 text-sm text-navy-900">
          <div className="flex items-center gap-3">
            <Loader2 className="h-5 w-5 animate-spin text-academic-600" />
            <div>
              <p className="font-bold">14-Agent LangGraph Pipeline Running Live...</p>
              <p className="text-xs text-slate-600">
                Searching academic APIs, summarizing papers, finding research gaps, verifying citations &amp; drafting review.
              </p>
            </div>
          </div>
          <span className="rounded-lg bg-white px-3 py-1 font-mono text-xs font-bold text-academic-600 shadow-sm">
            {elapsedSec}s
          </span>
        </div>
      )}

      {statusMsg && (
        <div className="flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {statusMsg}
        </div>
      )}
      {errorMsg && (
        <div className="flex items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700">
          <AlertTriangle className="h-4 w-4 shrink-0" /> {errorMsg}
        </div>
      )}

      {/* NEW: Live Results Snapshot right inside Workspace (so user ALWAYS sees what was produced!) */}
      {(papers.length > 0 || gaps.length > 0 || latestReview) && (
        <Card className="border-blue-200/80 bg-gradient-to-br from-white via-blue-50/25 to-slate-50/60 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-academic-600" />
              <h2 className="text-base font-bold text-navy-900">Project Output Summary</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              {papers.length > 0 && gaps.length === 0 && (
                <Button size="sm" variant="secondary" disabled={gapMutation.isPending} onClick={() => gapMutation.mutate()}>
                  {gapMutation.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                  Generate Gaps Now
                </Button>
              )}
              <Link to="/copilot"><Button size="sm" variant="outline"><Bot className="h-3.5 w-3.5" /> Ask Copilot</Button></Link>
              <Link to="/reports"><Button size="sm" variant="outline">Export Report →</Button></Link>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {[
              { label: "Papers", value: papers.length, to: "/library" },
              { label: "AI Summaries", value: summariesCount, to: "/library" },
              { label: "Gap Suggestions", value: gaps.length, to: "/gaps" },
              { label: "Review Words", value: reviewWords, to: "/editor" },
              { label: "LLM Provider", value: latestRun?.llm_provider_used || "—", to: "/settings" },
              { label: "Run Tokens", value: latestRun?.total_tokens_used ?? 0, to: "/settings" },
            ].map((item) => (
              <Link key={item.label} to={item.to} className="rounded-xl border border-slate-200/80 bg-white p-3 hover:border-academic-500 transition-colors">
                <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">{item.label}</p>
                <p className="mt-1 truncate font-mono text-lg font-bold text-navy-900">{item.value}</p>
              </Link>
            ))}
          </div>

          {/* Preview: Research Questions & Gaps */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200/80 bg-white p-4">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold text-navy-900">Drafted Research Questions</span>
                <Link to="/editor" className="text-[11px] font-semibold text-academic-600 hover:underline">Open Editor →</Link>
              </div>
              {latestReview && latestReview.research_questions.length > 0 ? (
                <ul className="space-y-1.5 text-xs text-slate-700 list-disc pl-4">
                  {latestReview.research_questions.slice(0, 4).map((q, i) => <li key={i}>{q}</li>)}
                </ul>
              ) : (
                <p className="text-xs text-slate-400">Run the multi-agent pipeline to draft research questions.</p>
              )}
            </div>

            <div className="rounded-xl border border-slate-200/80 bg-white p-4">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-bold text-navy-900">Suggested Research Gaps ({gaps.length})</span>
                <Link to="/gaps" className="text-[11px] font-semibold text-academic-600 hover:underline">Inspect All →</Link>
              </div>
              {gaps.length > 0 ? (
                <ul className="space-y-1.5 text-xs">
                  {gaps.slice(0, 3).map((g) => (
                    <li key={g.id} className="flex items-start gap-2">
                      <Badge variant="amber" className="capitalize shrink-0">{g.category}</Badge>
                      <span className="text-slate-700 line-clamp-1">{g.title}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-slate-400">No gaps generated yet — click &ldquo;Generate Gaps Now&rdquo; above.</p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap gap-2 pt-1">
            {[
              { to: "/library", label: "Papers & Summaries", icon: BookOpen },
              { to: "/compare", label: "Comparison Matrix", icon: ArrowRight },
              { to: "/gaps", label: "Gap Workspace", icon: Sparkles },
              { to: "/graph", label: "Knowledge Graph", icon: ArrowRight },
              { to: "/editor", label: "Review Editor", icon: ArrowRight },
              { to: "/analytics", label: "Charts & Authors", icon: ArrowRight },
            ].map((lnk) => (
              <Link key={lnk.to} to={lnk.to}>
                <Button size="sm" variant="outline">{lnk.label} →</Button>
              </Link>
            ))}
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Controls & PDF Upload */}
        <div className="space-y-6 lg:col-span-5">
          <Card className="p-5 space-y-4">
            <h2 className="text-sm font-bold text-navy-900">Topic &amp; Academic Search Controls</h2>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Research Topic</label>
              <textarea
                rows={2}
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Domain</label>
                <input
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">From</label>
                  <input type="number" value={yearFrom} onChange={(e) => setYearFrom(e.target.value)} className="w-full rounded-xl border border-slate-200 px-2.5 py-2 text-sm" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">To</label>
                  <input type="number" value={yearTo} onChange={(e) => setYearTo(e.target.value)} className="w-full rounded-xl border border-slate-200 px-2.5 py-2 text-sm" />
                </div>
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Keywords</label>
              <input value={keywords} onChange={(e) => setKeywords(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Inclusion Criteria</label>
              <input value={inclusionCriteria} onChange={(e) => setInclusionCriteria(e.target.value)} className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <span className="mb-1.5 block text-xs font-semibold text-slate-700">Academic APIs</span>
              <div className="flex flex-wrap gap-2">
                {ALL_SOURCES.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => toggleSource(s)}
                    className={`rounded-lg border px-3 py-1.5 text-xs font-semibold capitalize transition-all ${
                      sources.includes(s)
                        ? "border-navy-900 bg-navy-900 text-white"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap gap-2.5 pt-2">
              <Button variant="outline" disabled={searchMutation.isPending || sources.length === 0} onClick={() => searchMutation.mutate()}>
                {searchMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                Search Academic APIs
              </Button>
              <Button variant="secondary" disabled={workflowMutation.isPending || sources.length === 0} onClick={() => workflowMutation.mutate()}>
                {workflowMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                Run Multi-Agent Pipeline
              </Button>
            </div>
          </Card>

          <Card className="p-5">
            <h2 className="text-sm font-bold text-navy-900">Upload Research PDF</h2>
            <p className="mt-1 text-xs text-slate-500">Extracts sections, page numbers, and indexes RAG chunks (max 25 MB).</p>
            <label className="mt-3 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-200 bg-slate-50/70 px-4 py-6 text-center transition-colors hover:border-academic-500 hover:bg-blue-50/30">
              {uploadMutation.isPending ? <Loader2 className="h-6 w-6 animate-spin text-academic-600" /> : <FileUp className="h-6 w-6 text-academic-600" />}
              <span className="mt-2 text-xs font-semibold text-navy-900">
                {uploadMutation.isPending ? "Extracting PDF pages..." : "Click to select a PDF paper"}
              </span>
              <input
                type="file"
                accept="application/pdf,.pdf"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) uploadMutation.mutate(file);
                  e.target.value = "";
                }}
              />
            </label>
          </Card>

          <Card className="p-5">
            <div className="mb-3 flex items-center gap-2">
              <History className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-bold text-navy-900">Search History</h2>
            </div>
            {history.length === 0 ? (
              <p className="text-xs text-slate-400">No academic searches executed yet in this project.</p>
            ) : (
              <ul className="space-y-2">
                {history.slice(0, 6).map((h) => (
                  <li key={h.id} className="rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-navy-900 truncate">{h.query}</span>
                      <span className="font-mono text-[10px] text-slate-500 shrink-0">{h.results_count} res</span>
                    </div>
                    <div className="mt-1 flex items-center justify-between text-[10px] text-slate-400">
                      <span>{h.sources.join(", ")}</span>
                      <span>{formatRelativeTime(h.created_at)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>

        {/* Right: Agent Execution Monitor + RAG */}
        <div className="space-y-6 lg:col-span-7">
          <Card className="p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-navy-900">Agent Execution Monitor</h2>
                <p className="text-xs text-slate-500">Live step log from your 14-agent LangGraph run.</p>
              </div>
              {latestRun && (
                <div className="flex items-center gap-2">
                  <Badge variant={latestRun.status === "completed" ? "emerald" : latestRun.status === "awaiting_approval" ? "amber" : latestRun.status === "failed" ? "rose" : "blue"}>
                    {latestRun.status.replace("_", " ")}
                  </Badge>
                  {latestRun.status === "awaiting_approval" && (
                    <Button size="sm" variant="secondary" onClick={() => approveRunMutation.mutate(latestRun.id)}>
                      <ShieldCheck className="h-3.5 w-3.5" /> Approve
                    </Button>
                  )}
                </div>
              )}
            </div>

            {latestRun?.error_message && (
              <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">{latestRun.error_message}</div>
            )}

            {!latestRun ? (
              <div className="mt-5 rounded-2xl border border-dashed border-slate-200 py-12 text-center text-xs text-slate-500">
                <Sparkles className="mx-auto mb-2 h-5 w-5 text-slate-300" />
                No runs yet. Click <strong>Run Multi-Agent Pipeline</strong> to begin.
              </div>
            ) : (
              <div className="mt-5 space-y-2">
                {latestRun.steps.map((step, idx) => (
                  <motion.div
                    key={step.id}
                    initial={{ opacity: 0, x: -6 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: idx * 0.025 }}
                    className="flex items-start gap-3 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5"
                  >
                    <div className="mt-0.5 shrink-0">
                      {step.status === "completed" ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      ) : step.status === "failed" ? (
                        <XCircle className="h-4 w-4 text-rose-600" />
                      ) : step.status === "skipped" ? (
                        <Clock className="h-4 w-4 text-slate-400" />
                      ) : (
                        <AlertTriangle className="h-4 w-4 text-amber-500" />
                      )}
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-bold text-navy-900">
                          {step.step_order}. {step.agent_name}
                        </span>
                        <span className="font-mono text-[10px] text-slate-500">
                          {step.model_provider ? `${step.model_provider} · ` : ""}
                          {step.duration_ms}ms · {step.status}
                        </span>
                      </div>
                      <p className="mt-0.5 text-xs text-slate-600">{step.summary}</p>
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </Card>

          <Card className="p-5">
            <h2 className="text-base font-bold text-navy-900">Hybrid RAG Evidence Search</h2>
            <form
              className="mt-3 flex gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                if (ragQuery.trim()) ragMutation.mutate();
              }}
            >
              <input
                value={ragQuery}
                onChange={(e) => setRagQuery(e.target.value)}
                placeholder="Search evidence passages..."
                className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2 text-sm focus:border-academic-500 focus:outline-none"
              />
              <Button type="submit" disabled={ragMutation.isPending}>
                {ragMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : "Retrieve"}
              </Button>
            </form>
            {ragNote && <p className="mt-2 text-[11px] text-slate-500">{ragNote}</p>}
            <div className="mt-4 space-y-2.5">
              {ragResults.map((chunk) => (
                <div key={chunk.chunk_id} className="rounded-xl border border-slate-200 bg-white p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                    <Link to={`/papers/${chunk.paper_id}`} className="font-bold text-navy-900 hover:text-academic-600">{chunk.paper_title}</Link>
                    <div className="flex items-center gap-2 font-mono text-slate-500">
                      {chunk.page_number && <Badge variant="blue">p. {chunk.page_number}</Badge>}
                      <Badge variant="emerald">{chunk.combined_score.toFixed(2)}</Badge>
                    </div>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700">{chunk.content}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </PageTransition>
  );
}
