import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowRight, Layers, Loader2, Play, Sparkles } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Badge, Button, Card, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";

interface ModelSample {
  id: string;
  title: string;
  domain: string;
  year_from: number;
  year_to: number;
  keywords: string[];
  description: string;
  paper_count: number;
  gap_count: number;
  label: string;
}

export function SamplesPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { setActiveProjectId, refreshProjects } = useProject();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data: samples = [], isLoading } = useQuery({
    queryKey: ["model-samples"],
    queryFn: async () => (await api.get<ModelSample[]>("/samples")).data,
  });

  const loadSampleMutation = useMutation({
    mutationFn: async (sampleId: string) =>
      (await api.post<{ project_id: string }>(`/samples/${sampleId}/load`)).data,
    onSuccess: (res) => {
      setBusyId(null);
      setActiveProjectId(res.project_id);
      refreshProjects();
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      navigate("/workspace");
    },
    onError: (err) => {
      setBusyId(null);
      setError(getApiErrorMessage(err));
    },
  });

  const runLiveTopic = async (sample: ModelSample) => {
    setError(null);
    setBusyId(`live-${sample.id}`);
    try {
      const { data: proj } = await api.post<{ id: string }>("/projects", {
        title: sample.title,
        domain: sample.domain,
        description: sample.description,
        year_from: sample.year_from,
        year_to: sample.year_to,
        keywords: sample.keywords,
      });
      setActiveProjectId(proj.id);
      refreshProjects();
      await api.post(`/projects/${proj.id}/workflows/run`, {
        topic: sample.title,
        domain: sample.domain,
        keywords: sample.keywords,
        sources: ["openalex", "crossref", "arxiv"],
        year_from: sample.year_from,
        year_to: sample.year_to,
        max_per_source: 6,
      });
      refreshProjects();
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["workflows", proj.id] });
      navigate("/workspace");
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Badge variant="amber" className="mb-2">5 Ready-to-Explore Model Samples</Badge>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900 sm:text-3xl">
            Model Samples &amp; Live Templates
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">
            Load a complete illustrative template to inspect every workspace instantly (clearly labeled{" "}
            <code className="rounded bg-slate-100 px-1 font-mono text-xs">sample_model</code>), or run the{" "}
            <strong>real live 14-agent pipeline</strong> on any topic using OpenAlex, Crossref, arXiv, and Gemini 2.5 Flash.
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">{error}</div>
      )}

      {isLoading ? (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5].map((n) => (
            <div key={n} className="h-64 rounded-2xl skeleton-shimmer" />
          ))}
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {samples.map((s, idx) => (
            <motion.div
              key={s.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.05 }}
            >
              <Card className="flex h-full flex-col justify-between p-6 hover:shadow-elevated">
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Badge variant="blue">{s.domain}</Badge>
                    <span className="font-mono text-[10px] font-semibold text-slate-400">
                      #{idx + 1} · {s.year_from}–{s.year_to}
                    </span>
                  </div>
                  <h2 className="mt-3 text-base font-bold leading-snug text-navy-900">{s.title}</h2>
                  <p className="mt-2 text-xs leading-relaxed text-slate-600">{s.description}</p>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {s.keywords.slice(0, 4).map((kw) => (
                      <span
                        key={kw}
                        className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-5 space-y-2 border-t border-slate-100 pt-4">
                  <div className="flex justify-between font-mono text-[10px] text-slate-500">
                    <span>{s.paper_count} sample papers</span>
                    <span>{s.gap_count} gap suggestion(s)</span>
                  </div>
                  <Button
                    size="sm"
                    variant="secondary"
                    className="w-full"
                    disabled={busyId !== null}
                    onClick={() => runLiveTopic(s)}
                  >
                    {busyId === `live-${s.id}` ? (
                      <><Loader2 className="h-3.5 w-3.5 animate-spin" /> Running Live AI Pipeline...</>
                    ) : (
                      <><Play className="h-3.5 w-3.5" /> Run Live AI Pipeline</>
                    )}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full"
                    disabled={busyId !== null}
                    onClick={() => {
                      setBusyId(s.id);
                      loadSampleMutation.mutate(s.id);
                    }}
                  >
                    {busyId === s.id ? (
                      <><Loader2 className="h-3.5 w-3.5 animate-spin" /> Loading Sample...</>
                    ) : (
                      <><Layers className="h-3.5 w-3.5" /> Load Sample Preview <ArrowRight className="h-3 w-3" /></>
                    )}
                  </Button>
                </div>
              </Card>
            </motion.div>
          ))}
        </div>
      )}

      <div className="rounded-2xl border border-blue-200 bg-blue-50/60 px-5 py-3.5 text-xs text-navy-800 flex items-start gap-2.5">
        <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-academic-600" />
        <p>
          <strong>Transparency Guarantee:</strong> Clicking <em>Load Sample Preview</em> explicitly tags all fixture papers as{" "}
          <code className="font-mono">sample_model</code> so you always know what is an illustrative template vs. live retrieved literature. Clicking <em>Run Live AI Pipeline</em> calls real OpenAlex/Crossref/arXiv APIs and Gemini 2.5 Flash (failover → Groq → OpenRouter).
        </p>
      </div>
    </PageTransition>
  );
}
