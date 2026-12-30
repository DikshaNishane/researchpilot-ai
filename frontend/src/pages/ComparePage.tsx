import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GitCompare, Loader2, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import type { Comparison, Paper } from "@/types/api";

export function ComparePage() {
  const { activeProjectId } = useProject();
  const queryClient = useQueryClient();
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const { data: papers = [] } = useQuery({
    queryKey: ["papers", activeProjectId],
    queryFn: async () => (await api.get<Paper[]>("/papers", { params: { project_id: activeProjectId } })).data,
    enabled: Boolean(activeProjectId),
  });

  const { data: comparisons = [] } = useQuery({
    queryKey: ["comparisons", activeProjectId],
    queryFn: async () => (await api.get<Comparison[]>(`/projects/${activeProjectId}/comparisons`)).data,
    enabled: Boolean(activeProjectId),
  });

  const compareMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<Comparison>("/comparisons", {
          project_id: activeProjectId,
          paper_ids: selectedIds,
          use_llm: true,
        })
      ).data,
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["comparisons", activeProjectId] });
    },
    onError: (err) => setError(getApiErrorMessage(err)),
  });

  const toggle = (id: string) =>
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  if (!activeProjectId) {
    return (
      <PageTransition>
        <EmptyState
          icon={<GitCompare className="h-6 w-6" />}
          title="No active project selected"
          description="Select or create a project from the Dashboard to compare papers side-by-side."
          action={<Link to="/dashboard"><Button>Go to Dashboard</Button></Link>}
        />
      </PageTransition>
    );
  }

  const latest = comparisons[0];
  const fields = ["year", "source", "evidence_basis", "objective", "methodology", "datasets", "models", "key_findings", "limitations", "future_work"];

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Research Comparison Matrix</h1>
          <p className="mt-1 text-sm text-slate-500">
            Select two or more papers to generate an evidence-grounded side-by-side comparison.
          </p>
        </div>
        <Button
          disabled={selectedIds.length < 2 || compareMutation.isPending}
          onClick={() => compareMutation.mutate()}
        >
          {compareMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          Compare Selected ({selectedIds.length})
        </Button>
      </div>

      {error && <div className="rounded-xl bg-rose-50 px-4 py-3 text-xs text-rose-700 border border-rose-200">{error}</div>}

      {/* Paper selector */}
      <Card className="p-5">
        <h2 className="mb-3 text-sm font-bold text-navy-900">Choose Papers from Active Project</h2>
        {papers.length === 0 ? (
          <p className="text-xs text-slate-500">No papers in this project yet. Search or upload PDFs from the Workspace.</p>
        ) : (
          <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {papers.map((p) => {
              const checked = selectedIds.includes(p.id);
              return (
                <button
                  key={p.id}
                  onClick={() => toggle(p.id)}
                  className={`rounded-xl border p-3 text-left text-xs transition-all ${
                    checked
                      ? "border-academic-500 bg-blue-50/70 ring-1 ring-academic-500/30"
                      : "border-slate-200 bg-white hover:bg-slate-50"
                  }`}
                >
                  <div className="font-semibold text-navy-900 line-clamp-2">{p.title}</div>
                  <div className="mt-1 flex items-center gap-2 text-[10px] text-slate-500">
                    <span>{p.publication_year || "n.d."}</span>
                    <span className="uppercase">{p.source}</span>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </Card>

      {/* Latest Matrix */}
      {latest ? (
        <Card className="overflow-hidden">
          <div className="border-b border-slate-100 bg-slate-50/80 px-5 py-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-navy-900">{latest.title}</h2>
              <Badge variant="navy">{latest.generated_by || "matrix"}</Badge>
            </div>
            {latest.synthesis_notes && (
              <p className="mt-2 text-xs leading-relaxed text-slate-600">{latest.synthesis_notes}</p>
            )}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[780px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-white">
                  <th className="w-40 p-3 font-bold uppercase tracking-wider text-slate-500">Criterion</th>
                  {latest.matrix_rows.map((row, i) => (
                    <th key={i} className="min-w-[230px] p-3 font-bold text-navy-900">
                      {String(row.paper_title || `Paper ${i + 1}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {fields.map((field) => (
                  <tr key={field} className="align-top hover:bg-slate-50/60">
                    <td className="p-3 font-semibold capitalize text-navy-900">
                      {field.replace("_", " ")}
                    </td>
                    {latest.matrix_rows.map((row, i) => (
                      <td key={i} className="p-3 leading-relaxed text-slate-600">
                        {String(row[field] ?? "Not stated")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        <EmptyState
          icon={<GitCompare className="h-6 w-6" />}
          title="No comparison matrix yet"
          description="Select at least 2 papers above and click Compare Selected to build a structured comparison table."
        />
      )}
    </PageTransition>
  );
}
