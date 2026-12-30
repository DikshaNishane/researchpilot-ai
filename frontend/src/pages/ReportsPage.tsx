import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileOutput, Loader2, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/utils";
import type { ReportItem } from "@/types/api";

const REPORT_TYPES = [
  { id: "literature_review", label: "Literature Review" },
  { id: "comparison_matrix", label: "Comparison Matrix" },
  { id: "research_gaps", label: "Research Gap Report" },
  { id: "questions_objectives", label: "Research Questions & Objectives" },
];

const EXPORT_FORMATS = [
  { id: "pdf", label: "PDF (.pdf)" },
  { id: "docx", label: "DOCX (.docx)" },
  { id: "bibtex", label: "BibTeX (.bib)" },
  { id: "ris", label: "RIS (.ris)" },
  { id: "csv", label: "CSV Matrix (.csv)" },
];

export function ReportsPage() {
  const { activeProjectId } = useProject();
  const queryClient = useQueryClient();
  const [reportType, setReportType] = useState("literature_review");
  const [exportFormat, setExportFormat] = useState("pdf");
  const [approved, setApproved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { data: reports = [] } = useQuery({
    queryKey: ["reports", activeProjectId],
    queryFn: async () => (await api.get<ReportItem[]>(`/projects/${activeProjectId}/reports`)).data,
    enabled: Boolean(activeProjectId),
  });

  const exportMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<ReportItem>("/reports/export", {
          project_id: activeProjectId,
          report_type: reportType,
          export_format: exportFormat,
          human_approved: approved,
        })
      ).data,
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["reports", activeProjectId] });
    },
    onError: (err) => setError(getApiErrorMessage(err)),
  });

  const downloadFile = async (report: ReportItem) => {
    const res = await api.get(`/reports/${report.id}/download`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${report.report_type}.${report.export_format === "bibtex" ? "bib" : report.export_format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!activeProjectId) {
    return (
      <PageTransition>
        <EmptyState
          icon={<FileOutput className="h-6 w-6" />}
          title="No active project selected"
          description="Select a research project from the Dashboard to generate and export reports."
          action={<Link to="/dashboard"><Button>Go to Dashboard</Button></Link>}
        />
      </PageTransition>
    );
  }

  return (
    <PageTransition className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Reports &amp; Exports</h1>
        <p className="mt-1 text-sm text-slate-500">
          Export publication-style landscape PDF &amp; DOCX reports including metadata summary header, styled{" "}
          <strong>Literature Review Matrix Table</strong>, <strong>Suggested Research Gaps Table</strong>, Research Questions &amp; Objectives, and numbered <strong>IEEE + APA References</strong> — plus BibTeX, RIS, and CSV.
        </p>
      </div>

      <Card className="p-6 space-y-5">
        {error && <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>}
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-bold text-navy-900">Report Type</label>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm"
            >
              {REPORT_TYPES.map((r) => (
                <option key={r.id} value={r.id}>{r.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-bold text-navy-900">Export Format</label>
            <select
              value={exportFormat}
              onChange={(e) => setExportFormat(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm"
            >
              {EXPORT_FORMATS.map((f) => (
                <option key={f.id} value={f.id}>{f.label}</option>
              ))}
            </select>
          </div>
        </div>

        <label className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={approved}
            onChange={(e) => setApproved(e.target.checked)}
            className="mt-0.5 rounded border-slate-300"
          />
          <span>
            <strong className="text-navy-900">Human Review Acknowledgement:</strong> I have reviewed AI-generated content, citations, and scope caveats before exporting conclusions.
          </span>
        </label>

        <Button disabled={exportMutation.isPending} onClick={() => exportMutation.mutate()}>
          {exportMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileOutput className="h-4 w-4" />}
          Generate &amp; Save Export
        </Button>
      </Card>

      {/* Generated History */}
      <Card className="p-6">
        <h2 className="mb-4 text-base font-bold text-navy-900">Generated Exports</h2>
        {reports.length === 0 ? (
          <p className="text-xs text-slate-500">No reports exported yet for this project.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {reports.map((rep) => (
              <div key={rep.id} className="flex flex-wrap items-center justify-between gap-3 py-3.5">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-navy-900">{rep.title}</span>
                    <Badge variant="navy" className="uppercase">{rep.export_format}</Badge>
                    {rep.human_approved && (
                      <Badge variant="emerald">
                        <ShieldCheck className="h-3 w-3" /> Reviewed
                      </Badge>
                    )}
                  </div>
                  <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                    {formatBytes(rep.file_size_bytes)} · {formatDate(rep.created_at)}
                  </p>
                </div>
                <Button size="sm" variant="outline" onClick={() => downloadFile(rep)}>
                  <Download className="h-3.5 w-3.5" /> Download
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </PageTransition>
  );
}
