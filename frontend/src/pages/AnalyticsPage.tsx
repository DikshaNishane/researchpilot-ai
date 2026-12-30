import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BarChart3 } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api } from "@/lib/api";
import type { AnalyticsData, AuthorAnalytics, SourceCoverageReport } from "@/types/api";

const COLORS = ["#6366F1", "#0EA5E9", "#10B981", "#F59E0B", "#8B5CF6", "#F43F5E"];

export function AnalyticsPage() {
  const { activeProjectId } = useProject();
  const [scope, setScope] = useState<"project" | "all">(activeProjectId ? "project" : "all");

  const { data } = useQuery({
    queryKey: ["analytics", scope === "project" ? activeProjectId : "all"],
    queryFn: async () =>
      (
        await api.get<AnalyticsData>("/analytics", {
          params: scope === "project" && activeProjectId ? { project_id: activeProjectId } : {},
        })
      ).data,
  });

  const { data: authorsData } = useQuery({
    queryKey: ["analytics-authors", scope === "project" ? activeProjectId : "all"],
    queryFn: async () =>
      (
        await api.get<AuthorAnalytics>("/analytics/authors", {
          params: scope === "project" && activeProjectId ? { project_id: activeProjectId } : {},
        })
      ).data,
  });

  const { data: coverage } = useQuery({
    queryKey: ["source-coverage", activeProjectId],
    queryFn: async () => (await api.get<SourceCoverageReport>(`/projects/${activeProjectId}/source-coverage`)).data,
    enabled: Boolean(activeProjectId && scope === "project"),
  });

  const hasData = (data?.total_papers ?? 0) > 0;

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Research Analytics</h1>
          <p className="mt-1 text-sm text-slate-500">
            Visual distributions computed strictly from your real retrieved papers, summaries, and gaps.
          </p>
        </div>
        <div className="flex items-center gap-1 rounded-xl border border-slate-200 bg-white p-1">
          <button
            onClick={() => setScope("project")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${scope === "project" ? "bg-navy-900 text-white" : "text-slate-600"}`}
          >
            Active Project
          </button>
          <button
            onClick={() => setScope("all")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${scope === "all" ? "bg-navy-900 text-white" : "text-slate-600"}`}
          >
            All Projects
          </button>
        </div>
      </div>

      {!hasData ? (
        <EmptyState
          icon={<BarChart3 className="h-6 w-6" />}
          title="No analytics data available yet"
          description="Charts will automatically populate once you retrieve academic papers or upload PDFs. ResearchPilot AI never renders random placeholder charts."
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: "Total Papers", value: data!.total_papers },
              { label: "Full-Text PDFs", value: data!.full_text_papers },
              { label: "Metadata-Only", value: data!.metadata_only_papers },
              { label: "Open Access", value: data!.open_access_papers },
            ].map((k) => (
              <Card key={k.label} className="p-5">
                <span className="text-xs font-semibold text-slate-500">{k.label}</span>
                <p className="mt-2 font-mono text-3xl font-bold text-navy-900">{k.value}</p>
              </Card>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Papers by Year */}
            <Card className="p-5">
              <h2 className="mb-4 text-sm font-bold text-navy-900">Papers by Publication Year</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data!.papers_by_year}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.16)" />
                    <XAxis dataKey="year" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Papers" fill="#6366F1" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Source Distribution */}
            <Card className="p-5">
              <h2 className="mb-4 text-sm font-bold text-navy-900">Publication Source Distribution</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data!.source_distribution}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={95}
                      label
                    >
                      {data!.source_distribution.map((_, idx) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Research Trend Timeline */}
            <Card className="p-5">
              <h2 className="mb-4 text-sm font-bold text-navy-900">Research &amp; Open-Access Trend Timeline</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data!.trend_timeline}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.16)" />
                    <XAxis dataKey="year" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Area type="monotone" dataKey="total" name="Total Papers" stroke="#6366F1" fill="#6366F1" fillOpacity={0.28} />
                    <Area type="monotone" dataKey="open_access" name="Open Access" stroke="#10B981" fill="#10B981" fillOpacity={0.24} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Top Keywords */}
            <Card className="p-5">
              <h2 className="mb-4 text-sm font-bold text-navy-900">Frequently Occurring Keywords</h2>
              <div className="h-72">
                {data!.top_keywords.length === 0 ? (
                  <div className="flex h-full items-center justify-center text-xs text-slate-400">
                    No keywords extracted yet.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data!.top_keywords.slice(0, 8)} layout="vertical" margin={{ left: 30 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(56,189,248,0.16)" />
                      <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="keyword" width={110} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Occurrences" fill="#0EA5E9" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </Card>
          </div>

          {/* Author & Institution Analytics */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="mb-3 text-sm font-bold text-navy-900">
                Top Authors ({authorsData?.total_unique_authors ?? 0} unique)
              </h2>
              {(!authorsData?.top_authors || authorsData.top_authors.length === 0) ? (
                <p className="py-6 text-xs text-slate-400">No author records available yet.</p>
              ) : (
                <ul className="divide-y divide-slate-100 text-xs">
                  {authorsData.top_authors.slice(0, 8).map((a) => (
                    <li key={a.name} className="flex items-center justify-between py-2">
                      <span className="font-medium text-navy-900">{a.name}</span>
                      <span className="font-mono text-slate-500">{a.papers} paper(s)</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
            <Card className="p-5">
              <h2 className="mb-3 text-sm font-bold text-navy-900">Top Institutions</h2>
              {(!authorsData?.top_institutions || authorsData.top_institutions.length === 0) ? (
                <p className="py-6 text-xs text-slate-400">No institutional affiliation metadata returned yet.</p>
              ) : (
                <ul className="divide-y divide-slate-100 text-xs">
                  {authorsData.top_institutions.slice(0, 8).map((inst) => (
                    <li key={inst.name} className="flex items-center justify-between py-2">
                      <span className="font-medium text-navy-900 truncate pr-3">{inst.name}</span>
                      <span className="font-mono text-slate-500 shrink-0">{inst.papers}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          {/* Source Coverage & Search Reproducibility */}
          {coverage && (
            <Card className="p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-bold text-navy-900">Source Coverage &amp; Search Reproducibility</h2>
                <span className="font-mono text-[11px] text-slate-500">
                  Years: {coverage.year_range_actual.min || "—"}–{coverage.year_range_actual.max || "—"} · DOI: {coverage.with_doi}/{coverage.total_papers} · Abstracts: {coverage.with_abstract}/{coverage.total_papers}
                </span>
              </div>
              <p className="text-xs text-slate-500">{coverage.coverage_notice}</p>
              {coverage.reproducible_searches.length > 0 && (
                <div className="overflow-x-auto rounded-xl border border-slate-100">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-500">
                      <tr>
                        <th className="p-2.5 font-semibold">Query</th>
                        <th className="p-2.5 font-semibold">Sources</th>
                        <th className="p-2.5 font-semibold">Years</th>
                        <th className="p-2.5 font-semibold">Returned</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {coverage.reproducible_searches.slice(0, 5).map((sh) => (
                        <tr key={sh.id}>
                          <td className="p-2.5 font-medium text-navy-900">{sh.query}</td>
                          <td className="p-2.5 font-mono text-[11px] text-slate-600">{sh.sources.join(", ")}</td>
                          <td className="p-2.5 font-mono text-[11px] text-slate-500">{sh.year_from || "any"}–{sh.year_to || "any"}</td>
                          <td className="p-2.5 font-mono text-slate-700">{sh.results_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          )}
        </>
      )}
    </PageTransition>
  );
}
