import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, ExternalLink, FileText, Search, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api } from "@/lib/api";
import type { Paper } from "@/types/api";

export function LibraryPage() {
  const { activeProjectId, refreshProjects } = useProject();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [source, setSource] = useState("");
  const [scope, setScope] = useState<"project" | "all">(activeProjectId ? "project" : "all");

  const { data: papers = [], isLoading } = useQuery({
    queryKey: ["papers", scope === "project" ? activeProjectId : "all", search, source],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (scope === "project" && activeProjectId) params.project_id = activeProjectId;
      if (search.trim()) params.search = search.trim();
      if (source) params.source = source;
      return (await api.get<Paper[]>("/papers", { params })).data;
    },
  });

  const statusMutation = useMutation({
    mutationFn: async ({ paperId, reading_status }: { paperId: string; reading_status: string }) => {
      if (!activeProjectId) return;
      await api.patch(`/projects/${activeProjectId}/papers/${paperId}`, { reading_status });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["papers"] }),
  });

  const deleteMutation = useMutation({
    mutationFn: async (paperId: string) => api.delete(`/papers/${paperId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["papers"] });
      refreshProjects();
    },
  });

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Paper Library</h1>
          <p className="mt-1 text-sm text-slate-500">
            Browse real retrieved metadata records and uploaded full-text PDF documents.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white p-1">
          <button
            onClick={() => setScope("project")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
              scope === "project" ? "bg-navy-900 text-white" : "text-slate-600"
            }`}
          >
            Active Project
          </button>
          <button
            onClick={() => setScope("all")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
              scope === "all" ? "bg-navy-900 text-white" : "text-slate-600"
            }`}
          >
            All Papers
          </button>
        </div>
      </div>

      {/* Filters */}
      <Card className="flex flex-wrap items-center gap-3 p-4">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by title, abstract, or DOI..."
            className="w-full rounded-xl border border-slate-200 pl-9 pr-3 py-2 text-sm focus:border-academic-500 focus:outline-none"
          />
        </div>
        <select
          value={source}
          onChange={(e) => setSource(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-navy-900"
        >
          <option value="">All Sources</option>
          <option value="openalex">OpenAlex</option>
          <option value="crossref">Crossref</option>
          <option value="arxiv">arXiv</option>
          <option value="upload">Uploaded PDF</option>
        </select>
      </Card>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-44 rounded-2xl skeleton-shimmer" />
          ))}
        </div>
      ) : papers.length === 0 ? (
        <EmptyState
          icon={<BookOpen className="h-6 w-6" />}
          title="No papers in your library yet"
          description="Use the Research Workspace to search OpenAlex, Crossref, or arXiv, or upload your own research PDFs."
          action={
            <Link to="/workspace">
              <Button>Open Research Workspace</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {papers.map((p) => (
            <Card key={p.id} className="flex flex-col justify-between p-5 hover:shadow-elevated">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant={p.source === "sample_model" ? "amber" : "navy"} className="uppercase">
                      {p.source === "sample_model" ? "Sample Model" : p.source}
                    </Badge>
                    <Badge variant={p.has_full_text ? "emerald" : "slate"}>
                      {p.has_full_text ? "Full Text PDF" : "Metadata Record"}
                    </Badge>
                    {p.is_open_access === true && <Badge variant="blue">Open Access</Badge>}
                  </div>
                  <span className="font-mono text-xs font-semibold text-slate-500">
                    {p.publication_year || "n.d."}
                  </span>
                </div>
                <Link to={`/papers/${p.id}`} className="mt-3 block text-base font-bold text-navy-900 hover:text-academic-600 transition-colors">
                  {p.title}
                </Link>
                <p className="mt-1 text-xs text-slate-500">
                  {p.authors.slice(0, 4).map((a) => a.name).join(", ") || "Authors not listed"}
                </p>
                {p.abstract ? (
                  <p className="mt-2.5 line-clamp-3 text-xs leading-relaxed text-slate-600">{p.abstract}</p>
                ) : p.latest_summary?.objective ? (
                  <p className="mt-2.5 line-clamp-3 text-xs leading-relaxed text-slate-600">
                    <span className="font-semibold text-navy-800">Objective: </span>{p.latest_summary.objective}
                  </p>
                ) : (
                  <p className="mt-2.5 text-[11px] italic text-slate-400">
                    No publisher abstract available — open paper to upload PDF or generate AI summary.
                  </p>
                )}
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                <div className="flex items-center gap-2">
                  {activeProjectId && (
                    <select
                      value={p.reading_status || "unread"}
                      onChange={(e) => statusMutation.mutate({ paperId: p.id, reading_status: e.target.value })}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-700"
                    >
                      <option value="unread">Unread</option>
                      <option value="reading">Reading</option>
                      <option value="reviewed">Reviewed</option>
                    </select>
                  )}
                  {p.source_url && (
                    <a
                      href={p.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-academic-600 hover:underline"
                    >
                      Source <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
                <div className="flex items-center gap-1.5">
                  <Link to={`/papers/${p.id}`}>
                    <Button variant="outline" size="sm">
                      <FileText className="h-3.5 w-3.5" /> Inspect
                    </Button>
                  </Link>
                  <button
                    onClick={() => deleteMutation.mutate(p.id)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    aria-label="Delete paper"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </PageTransition>
  );
}
