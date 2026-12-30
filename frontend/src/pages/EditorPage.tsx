import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { History, Loader2, PenTool, Save, ShieldCheck, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import { formatRelativeTime } from "@/lib/utils";
import type { LiteratureReview, Paper, ReviewSection } from "@/types/api";

export function EditorPage() {
  const { activeProjectId } = useProject();
  const queryClient = useQueryClient();

  const { data: reviews = [] } = useQuery({
    queryKey: ["reviews", activeProjectId],
    queryFn: async () => (await api.get<LiteratureReview[]>(`/projects/${activeProjectId}/reviews`)).data,
    enabled: Boolean(activeProjectId),
  });

  const { data: papers = [] } = useQuery({
    queryKey: ["papers", activeProjectId],
    queryFn: async () => (await api.get<Paper[]>("/papers", { params: { project_id: activeProjectId } })).data,
    enabled: Boolean(activeProjectId),
  });

  const activeReview = reviews[0];
  const [sections, setSections] = useState<ReviewSection[]>([]);
  const [title, setTitle] = useState("");
  const [citationStyle, setCitationStyle] = useState("APA");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [regenInstruction, setRegenInstruction] = useState("Make more concise and emphasize empirical evidence");

  useEffect(() => {
    if (activeReview) {
      setSections(activeReview.sections);
      setTitle(activeReview.title);
      setCitationStyle(activeReview.citation_style);
    }
  }, [activeReview?.id, activeReview?.version_number]);

  const generateMutation = useMutation({
    mutationFn: async () =>
      (await api.post<LiteratureReview>("/reviews/generate", { project_id: activeProjectId, citation_style: citationStyle })).data,
    onSuccess: () => {
      setErr(null);
      setMsg("Draft generated. Review citations carefully before finalizing.");
      queryClient.invalidateQueries({ queryKey: ["reviews", activeProjectId] });
    },
    onError: (e) => setErr(getApiErrorMessage(e)),
  });

  const saveMutation = useMutation({
    mutationFn: async (human_approved?: boolean) =>
      (
        await api.patch<LiteratureReview>(`/reviews/${activeReview.id}`, {
          title,
          sections,
          citation_style: citationStyle,
          human_approved: human_approved ?? activeReview.human_approved,
          version_note: human_approved ? "Approved for export" : "Saved manual edits",
        })
      ).data,
    onSuccess: () => {
      setErr(null);
      setMsg("Saved new version snapshot.");
      queryClient.invalidateQueries({ queryKey: ["reviews", activeProjectId] });
    },
    onError: (e) => setErr(getApiErrorMessage(e)),
  });

  const regenMutation = useMutation({
    mutationFn: async (sec: ReviewSection) => {
      const { data } = await api.post<{ revised_text: string }>(`/reviews/${activeReview.id}/regenerate-paragraph`, {
        section_id: sec.id,
        instruction: regenInstruction,
        selected_text: sec.content.slice(0, 3000),
      });
      return { secId: sec.id, revised: data.revised_text };
    },
    onSuccess: ({ secId, revised }) => {
      setSections((prev) => prev.map((s) => (s.id === secId ? { ...s, content: revised } : s)));
      setMsg("Section regenerated. Click Save Version to persist.");
    },
    onError: (e) => setErr(getApiErrorMessage(e)),
  });

  const insertCitation = (secId: string, paper: Paper) => {
    const firstAuthor = paper.authors[0]?.name.split(" ").pop() || "Unknown";
    const cite = ` (${firstAuthor}, ${paper.publication_year || "n.d."})`;
    setSections((prev) =>
      prev.map((s) =>
        s.id === secId
          ? {
              ...s,
              content: s.content + cite,
              cited_paper_ids: Array.from(new Set([...s.cited_paper_ids, paper.id])),
            }
          : s
      )
    );
  };

  if (!activeProjectId) {
    return (
      <PageTransition>
        <EmptyState
          icon={<PenTool className="h-6 w-6" />}
          title="No active project selected"
          description="Select a project from the Dashboard to draft or edit your literature review."
          action={<Link to="/dashboard"><Button>Go to Dashboard</Button></Link>}
        />
      </PageTransition>
    );
  }

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Literature Review Editor</h1>
          <p className="mt-1 text-sm text-slate-500">
            Edit structured sections, insert inline citations, regenerate prose, and save version history.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={citationStyle}
            onChange={(e) => setCitationStyle(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold"
          >
            <option value="APA">APA Style</option>
            <option value="IEEE">IEEE Style</option>
          </select>
          <Button variant="outline" disabled={generateMutation.isPending} onClick={() => generateMutation.mutate()}>
            {generateMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Generate Draft
          </Button>
          {activeReview && (
            <>
              <Button disabled={saveMutation.isPending} onClick={() => saveMutation.mutate(undefined)}>
                <Save className="h-4 w-4" /> Save v{activeReview.version_number + 1}
              </Button>
              <Button variant="secondary" onClick={() => saveMutation.mutate(true)}>
                <ShieldCheck className="h-4 w-4" /> Approve
              </Button>
            </>
          )}
        </div>
      </div>

      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800">{msg}</div>}
      {err && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">{err}</div>}

      {!activeReview ? (
        <EmptyState
          icon={<PenTool className="h-6 w-6" />}
          title="No literature review draft yet"
          description="Click Generate Draft (requires an LLM API key configured in your project root .env file) or run the multi-agent pipeline from the Workspace."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-8">
            <Card className="p-5">
              <div className="flex items-center justify-between gap-2">
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full text-xl font-bold text-navy-900 focus:outline-none"
                />
                <Badge variant={activeReview.human_approved ? "emerald" : "amber"}>
                  {activeReview.human_approved ? "Approved" : `Draft v${activeReview.version_number}`}
                </Badge>
              </div>
            </Card>

            {sections.map((sec) => (
              <Card key={sec.id} className="p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <input
                    value={sec.heading}
                    onChange={(e) =>
                      setSections((prev) =>
                        prev.map((s) => (s.id === sec.id ? { ...s, heading: e.target.value } : s))
                      )
                    }
                    className="text-base font-bold text-navy-900 focus:outline-none"
                  />
                  <Button
                    size="sm"
                    variant="ghost"
                    disabled={regenMutation.isPending}
                    onClick={() => regenMutation.mutate(sec)}
                  >
                    <Sparkles className="h-3.5 w-3.5 text-academic-600" /> Regenerate
                  </Button>
                </div>
                <textarea
                  rows={6}
                  value={sec.content}
                  onChange={(e) =>
                    setSections((prev) =>
                      prev.map((s) => (s.id === sec.id ? { ...s, content: e.target.value } : s))
                    )
                  }
                  className="w-full rounded-xl border border-slate-200 p-3.5 font-serif text-[14px] leading-relaxed text-slate-800 focus:border-academic-500 focus:outline-none"
                />
                <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                  <span>Insert citation:</span>
                  {papers.slice(0, 4).map((p) => (
                    <button
                      key={p.id}
                      onClick={() => insertCitation(sec.id, p)}
                      className="rounded-md bg-slate-100 px-2 py-0.5 font-medium text-navy-800 hover:bg-blue-100"
                    >
                      + {p.authors[0]?.name.split(" ").pop() || "Ref"} ({p.publication_year || "n.d."})
                    </button>
                  ))}
                </div>
              </Card>
            ))}
          </div>

          <div className="space-y-4 lg:col-span-4">
            <Card className="p-5 space-y-3">
              <h2 className="text-sm font-bold text-navy-900">Regeneration Guidance</h2>
              <input
                value={regenInstruction}
                onChange={(e) => setRegenInstruction(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
              />
            </Card>

            <Card className="p-5 space-y-2.5">
              <h2 className="text-sm font-bold text-navy-900">Reference Panel ({papers.length})</h2>
              <div className="max-h-60 overflow-y-auto space-y-2">
                {papers.map((p) => (
                  <div key={p.id} className="rounded-xl border border-slate-100 bg-slate-50 p-2.5 text-[11px]">
                    <p className="font-semibold text-navy-900 line-clamp-2">{p.title}</p>
                    <p className="mt-0.5 text-slate-500">{p.publication_year || "n.d."} · {p.doi || p.source}</p>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-5 space-y-2.5">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-slate-500" />
                <h2 className="text-sm font-bold text-navy-900">Version History</h2>
              </div>
              {activeReview.versions.map((v) => (
                <div key={v.id} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                  <div>
                    <span className="font-bold text-navy-900">v{v.version_number}</span>{" "}
                    <span className="text-slate-500">{v.note}</span>
                  </div>
                  <button
                    onClick={() => setSections(v.sections_snapshot)}
                    className="font-semibold text-academic-600 hover:underline"
                  >
                    Restore
                  </button>
                </div>
              ))}
              {activeReview.versions.length > 0 && (
                <p className="text-[10px] text-slate-400">
                  Latest updated {formatRelativeTime(activeReview.updated_at)}
                </p>
              )}
            </Card>
          </div>
        </div>
      )}
    </PageTransition>
  );
}
