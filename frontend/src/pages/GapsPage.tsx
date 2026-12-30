import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Loader2, Sparkles, XCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import type { ResearchGap } from "@/types/api";

const CATEGORIES = ["", "methodological", "empirical", "theoretical", "contextual", "evaluation"];

export function GapsPage() {
  const { activeProjectId } = useProject();
  const queryClient = useQueryClient();
  const [category, setCategory] = useState("");
  const [focusArea, setFocusArea] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data: gaps = [] } = useQuery({
    queryKey: ["gaps", activeProjectId, category],
    queryFn: async () =>
      (
        await api.get<ResearchGap[]>(`/projects/${activeProjectId}/gaps`, {
          params: category ? { category } : {},
        })
      ).data,
    enabled: Boolean(activeProjectId),
  });

  const analyzeMutation = useMutation({
    mutationFn: async () =>
      (await api.post<ResearchGap[]>("/gaps/analyze", { project_id: activeProjectId, focus_area: focusArea || undefined })).data,
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["gaps", activeProjectId] });
    },
    onError: (err) => setError(getApiErrorMessage(err)),
  });

  const reviewMutation = useMutation({
    mutationFn: async ({ id, review_status }: { id: string; review_status: string }) =>
      (await api.patch(`/gaps/${id}`, { review_status })).data,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["gaps", activeProjectId] }),
  });

  if (!activeProjectId) {
    return (
      <PageTransition>
        <EmptyState
          icon={<Sparkles className="h-6 w-6" />}
          title="No active project selected"
          description="Select a project from the Dashboard to analyze suggested research gaps."
          action={<Link to="/dashboard"><Button>Go to Dashboard</Button></Link>}
        />
      </PageTransition>
    );
  }

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Research Gap Workspace</h1>
          <p className="mt-1 text-sm text-slate-500">
            Review literature-supported gap suggestions linked to retrieved passages and limitations.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            value={focusArea}
            onChange={(e) => setFocusArea(e.target.value)}
            placeholder="Optional focus area..."
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs focus:border-academic-500 focus:outline-none"
          />
          <Button disabled={analyzeMutation.isPending} onClick={() => analyzeMutation.mutate()}>
            {analyzeMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Run Gap Discovery Agent
          </Button>
        </div>
      </div>

      {/* Mandatory Transparency Disclaimer */}
      <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/80 px-5 py-3.5 text-xs text-amber-900">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <p>
          <strong>Important Scope Notice:</strong> Every item below is an <em>AI-suggested research gap</em>, NOT a proven novel discovery. Literature coverage is limited by the connected sources, publication date range, and extracted document text in this project.
        </p>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">{error}</div>}

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((c) => (
          <button
            key={c || "all"}
            onClick={() => setCategory(c)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold capitalize transition-all ${
              category === c
                ? "bg-navy-900 text-white"
                : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            {c || "All categories"}
          </button>
        ))}
      </div>

      {gaps.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="h-6 w-6" />}
          title="No suggested research gaps yet"
          description="Ensure your project has retrieved papers (and an LLM API key configured), then click Run Gap Discovery Agent."
        />
      ) : (
        <div className="space-y-4">
          {gaps.map((g) => (
            <Card key={g.id} className="p-6 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap gap-2">
                    <Badge variant="blue" className="capitalize">{g.category} gap</Badge>
                    <Badge variant="slate">Confidence: {g.confidence_level}</Badge>
                    <Badge variant="emerald">Coverage: {Math.round(g.evidence_coverage_score * 100)}%</Badge>
                    <Badge
                      variant={
                        g.review_status === "approved"
                          ? "emerald"
                          : g.review_status === "rejected"
                            ? "rose"
                            : "amber"
                      }
                    >
                      {g.review_status}
                    </Badge>
                  </div>
                  <h2 className="text-lg font-bold text-navy-900">{g.title}</h2>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => reviewMutation.mutate({ id: g.id, review_status: "approved" })}
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Accept
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => reviewMutation.mutate({ id: g.id, review_status: "rejected" })}
                  >
                    <XCircle className="h-3.5 w-3.5 text-rose-600" /> Dismiss
                  </Button>
                </div>
              </div>

              <p className="text-sm leading-relaxed text-slate-700">{g.explanation}</p>

              <div className="grid gap-4 rounded-xl bg-slate-50 p-4 text-xs md:grid-cols-2">
                <div>
                  <span className="font-bold text-navy-900">Existing Methods</span>
                  <p className="mt-1 text-slate-600">{g.existing_methods || "Not specified"}</p>
                </div>
                <div>
                  <span className="font-bold text-navy-900">Literature Limitations</span>
                  <p className="mt-1 text-slate-600">{g.literature_limitations || "Not specified"}</p>
                </div>
                <div>
                  <span className="font-bold text-navy-900">Contradicting Evidence</span>
                  <p className="mt-1 text-slate-600">{g.contradicting_evidence || "None noted"}</p>
                </div>
                <div>
                  <span className="font-bold text-navy-900">Possible Research Direction</span>
                  <p className="mt-1 text-slate-600">{g.proposed_direction || "Not specified"}</p>
                </div>
              </div>

              {g.evidence_records.length > 0 && (
                <div className="space-y-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    Supporting Evidence Passages ({g.evidence_records.length})
                  </span>
                  <div className="grid gap-2 md:grid-cols-2">
                    {g.evidence_records.slice(0, 4).map((ev) => (
                      <div key={ev.id} className="rounded-xl border border-slate-200 bg-white p-3 text-xs">
                        <div className="flex items-center justify-between text-[10px] font-mono text-slate-500">
                          <Link to={`/papers/${ev.paper_id}`} className="font-semibold text-academic-600 hover:underline">
                            Source Paper
                          </Link>
                          <span>{ev.page_number ? `p. ${ev.page_number}` : ev.section_title || "Abstract"}</span>
                        </div>
                        <p className="mt-1.5 font-serif italic text-slate-700 line-clamp-3">“{ev.excerpt}”</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </PageTransition>
  );
}
