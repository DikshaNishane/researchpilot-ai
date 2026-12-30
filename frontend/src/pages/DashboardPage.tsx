import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BookOpen,
  Compass,
  FolderKanban,
  Plus,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import { formatRelativeTime } from "@/lib/utils";
import type { DashboardData } from "@/types/api";

export function DashboardPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { setActiveProjectId, refreshProjects } = useProject();
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [domain, setDomain] = useState("");
  const [description, setDescription] = useState("");
  const [yearFrom, setYearFrom] = useState("2020");
  const [yearTo, setYearTo] = useState("2026");
  const [keywords, setKeywords] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: async () => (await api.get<DashboardData>("/dashboard")).data,
  });

  const createProject = useMutation({
    mutationFn: async () => {
      const payload = {
        title: title.trim(),
        domain: domain.trim() || undefined,
        description: description.trim() || undefined,
        year_from: yearFrom ? Number(yearFrom) : undefined,
        year_to: yearTo ? Number(yearTo) : undefined,
        keywords: keywords
          .split(",")
          .map((k) => k.trim())
          .filter(Boolean),
      };
      return (await api.post("/projects", payload)).data;
    },
    onSuccess: (proj) => {
      setActiveProjectId(proj.id);
      refreshProjects();
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setCreateOpen(false);
      setTitle("");
      setDomain("");
      setDescription("");
      setKeywords("");
      navigate("/workspace");
    },
    onError: (err) => setFormError(getApiErrorMessage(err)),
  });

  const deleteProject = useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/projects/${id}`);
    },
    onSuccess: () => {
      refreshProjects();
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const kpis = [
    { label: "Research Projects", value: data?.total_projects ?? 0, icon: FolderKanban, color: "text-navy-900 bg-navy-50" },
    { label: "Papers Collected", value: data?.total_papers ?? 0, icon: BookOpen, color: "text-academic-600 bg-blue-50" },
    { label: "Research Sessions", value: data?.total_sessions ?? 0, icon: Compass, color: "text-emerald-700 bg-emerald-50" },
    { label: "Suggested Gaps", value: data?.total_gaps ?? 0, icon: Sparkles, color: "text-amber-700 bg-amber-50" },
  ];

  return (
    <PageTransition className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900 sm:text-3xl">
            Research Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Live summary of your research projects, retrieved academic papers, and multi-agent sessions.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link to="/samples">
            <Button variant="secondary">5 Model Samples</Button>
          </Link>
          <Link to="/workspace">
            <Button variant="outline">Open Workspace</Button>
          </Link>
          <Button onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" /> New Project
          </Button>
        </div>
      </div>

      {/* Transparent LLM Config Banner */}
      {data && !data.llm_configured && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50/80 px-5 py-3.5 text-sm text-amber-900">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <p className="font-semibold">LLM Provider Not Configured</p>
              <p className="text-xs text-amber-800/90">
                Real academic search (OpenAlex, Crossref, arXiv), PDF extraction, RAG retrieval, citation metadata verification, and exports work immediately. Set{" "}
                <code className="rounded bg-amber-100 px-1 font-mono">GEMINI_API_KEY</code>,{" "}
                <code className="rounded bg-amber-100 px-1 font-mono">GROQ_API_KEY</code>, or{" "}
                <code className="rounded bg-amber-100 px-1 font-mono">OPENROUTER_API_KEY</code> in your project root{" "}
                <code className="rounded bg-amber-100 px-1 font-mono">.env</code> file (then restart the backend) to enable AI synthesis agents.
              </p>
            </div>
          </div>
          <Link to="/settings">
            <Button variant="outline" size="sm">View Provider Status</Button>
          </Link>
        </div>
      )}

      {/* Real KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map(({ label, value, icon: Icon, color }, i) => (
          <motion.div
            key={label}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
          >
            <Card className="p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500">{label}</span>
                <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${color}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-3 font-mono text-3xl font-bold text-navy-900">
                {isLoading ? "—" : value}
              </p>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Main Grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Recent Projects */}
        <div className="lg:col-span-8 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-navy-900">Research Projects</h2>
            <Badge variant={data?.llm_configured ? "emerald" : "slate"}>
              {data?.llm_configured ? `LLM: ${data.active_llm_provider}` : "Retrieval-Ready Mode"}
            </Badge>
          </div>

          {!isLoading && (!data?.recent_projects || data.recent_projects.length === 0) ? (
            <EmptyState
              icon={<FolderKanban className="h-6 w-6" />}
              title="No research projects yet"
              description="Create your first project to search OpenAlex, Crossref, and arXiv, upload PDFs, and orchestrate multi-agent literature reviews."
              action={
                <Button onClick={() => setCreateOpen(true)}>
                  <Plus className="h-4 w-4" /> Create First Project
                </Button>
              }
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {(data?.recent_projects || []).map((proj) => (
                <Card key={proj.id} className="group flex flex-col justify-between p-5 hover:shadow-elevated">
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <Badge variant="navy">{proj.domain || "General Research"}</Badge>
                      <button
                        onClick={() => deleteProject.mutate(proj.id)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 transition-colors"
                        aria-label={`Delete ${proj.title}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <h3 className="mt-3 text-base font-bold text-navy-900 group-hover:text-academic-600 transition-colors">
                      {proj.title}
                    </h3>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                      {proj.description || "No description provided."}
                    </p>
                  </div>
                  <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-3">
                    <div className="flex gap-3 font-mono text-[11px] text-slate-500">
                      <span>{proj.paper_count} papers</span>
                      <span>{proj.gap_count} gaps</span>
                    </div>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => {
                        setActiveProjectId(proj.id);
                        navigate("/workspace");
                      }}
                    >
                      Open <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* Recent Activity & Runs */}
        <div className="lg:col-span-4 space-y-4">
          <h2 className="text-lg font-bold text-navy-900">Recent Activity</h2>
          <Card className="p-4">
            {(!data?.recent_activity || data.recent_activity.length === 0) ? (
              <div className="py-8 text-center text-xs text-slate-500">
                <Activity className="mx-auto mb-2 h-5 w-5 text-slate-300" />
                No activity recorded yet.
              </div>
            ) : (
              <ul className="divide-y divide-slate-100">
                {data.recent_activity.map((act) => (
                  <li key={act.id} className="py-3 first:pt-1 last:pb-1">
                    <p className="text-xs font-medium text-slate-800">{act.message}</p>
                    <p className="mt-1 font-mono text-[10px] text-slate-400">
                      {formatRelativeTime(act.created_at)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>

      {/* Create Project Modal */}
      <AnimatePresence>
        {createOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/40 p-4 backdrop-blur-[2px]"
            onClick={() => setCreateOpen(false)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 12 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 12 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-elevated"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-navy-900">New Research Project</h2>
                <button
                  onClick={() => setCreateOpen(false)}
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-navy-900"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <form
                className="mt-4 space-y-3.5"
                onSubmit={(e) => {
                  e.preventDefault();
                  setFormError(null);
                  createProject.mutate();
                }}
              >
                {formError && (
                  <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">{formError}</div>
                )}
                <div>
                  <label className="mb-1 block text-xs font-semibold text-navy-900">Research Topic / Title</label>
                  <input
                    required
                    minLength={3}
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., Agentic AI for Autonomous Educational Course Generation"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-navy-900">Domain</label>
                    <input
                      value={domain}
                      onChange={(e) => setDomain(e.target.value)}
                      placeholder="e.g., AI in Education"
                      className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-navy-900">From</label>
                      <input
                        type="number"
                        value={yearFrom}
                        onChange={(e) => setYearFrom(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 px-2.5 py-2 text-sm focus:border-academic-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-navy-900">To</label>
                      <input
                        type="number"
                        value={yearTo}
                        onChange={(e) => setYearTo(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 px-2.5 py-2 text-sm focus:border-academic-500 focus:outline-none"
                      />
                    </div>
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-navy-900">Keywords (comma-separated)</label>
                  <input
                    value={keywords}
                    onChange={(e) => setKeywords(e.target.value)}
                    placeholder="multi-agent, curriculum, RAG, assessment"
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-navy-900">Scope / Description</label>
                  <textarea
                    rows={2}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Optional inclusion criteria or research focus..."
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
                  />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={createProject.isPending}>
                    {createProject.isPending ? "Creating..." : "Create Project"}
                  </Button>
                </div>
              </form>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </PageTransition>
  );
}
