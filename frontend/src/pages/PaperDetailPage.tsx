import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, ExternalLink, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { Badge, Button, Card, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";
import type { CitationItem, PaperDetail } from "@/types/api";

export function PaperDetailPage() {
  const { paperId } = useParams();
  const queryClient = useQueryClient();
  const { activeProjectId } = useProject();
  const [citeTab, setCiteTab] = useState<"apa" | "ieee" | "bibtex" | "ris">("apa");
  const [claim, setClaim] = useState("");
  const [checkUrl, setCheckUrl] = useState(false);
  const [verifyResult, setVerifyResult] = useState<CitationItem | null>(null);
  const [verifyErr, setVerifyErr] = useState<string | null>(null);
  const [sumErr, setSumErr] = useState<string | null>(null);
  const [absMsg, setAbsMsg] = useState<string | null>(null);
  const [copiedCite, setCopiedCite] = useState(false);

  const abstractMutation = useMutation({
    mutationFn: async () => (await api.post<{ abstract: string; caveat: string; generated_by: string }>(`/papers/${paperId}/generate-abstract`)).data,
    onSuccess: (res) => {
      setSumErr(null);
      setAbsMsg(`${res.caveat} (${res.generated_by})`);
      queryClient.invalidateQueries({ queryKey: ["paper", paperId, activeProjectId] });
      queryClient.invalidateQueries({ queryKey: ["papers"] });
    },
    onError: (err) => setSumErr(getApiErrorMessage(err)),
  });

  const summarizeMutation = useMutation({
    mutationFn: async () =>
      (await api.post(`/papers/${paperId}/summarize`, null, { params: activeProjectId ? { project_id: activeProjectId } : {} })).data,
    onSuccess: () => {
      setSumErr(null);
      queryClient.invalidateQueries({ queryKey: ["paper", paperId, activeProjectId] });
    },
    onError: (err) => setSumErr(getApiErrorMessage(err)),
  });

  const { data: paper, isLoading } = useQuery({
    queryKey: ["paper", paperId, activeProjectId],
    queryFn: async () =>
      (
        await api.get<PaperDetail>(`/papers/${paperId}`, {
          params: activeProjectId ? { project_id: activeProjectId } : {},
        })
      ).data,
    enabled: Boolean(paperId),
  });

  const verifyMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post<CitationItem>("/citations/verify", {
          project_id: activeProjectId || paper?.project_ids[0],
          paper_id: paperId,
          claim_text: claim.trim() || undefined,
          check_accessibility: checkUrl,
        })
      ).data,
    onSuccess: (res) => {
      setVerifyErr(null);
      setVerifyResult(res);
    },
    onError: (err) => setVerifyErr(getApiErrorMessage(err)),
  });

  if (isLoading) return <div className="h-72 rounded-2xl skeleton-shimmer" />;
  if (!paper) return <Card className="p-8 text-center text-sm text-slate-500">Paper not found.</Card>;

  const citationText =
    citeTab === "apa"
      ? paper.citation_apa
      : citeTab === "ieee"
        ? paper.citation_ieee
        : citeTab === "bibtex"
          ? paper.citation_bibtex
          : paper.citation_ris;

  return (
    <PageTransition className="space-y-6">
      <Link to="/library" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-navy-900">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to Library
      </Link>

      <Card className="p-6">
        <div className="flex flex-wrap gap-2">
          <Badge variant="navy" className="uppercase">{paper.source}</Badge>
          <Badge variant={paper.has_full_text ? "emerald" : "slate"}>
            {paper.has_full_text ? "Full Text Extracted" : "Metadata Only"}
          </Badge>
          {paper.is_open_access === true && <Badge variant="blue">Open Access</Badge>}
          <Badge variant="slate">{paper.chunk_count} RAG chunks</Badge>
          <Button size="sm" variant="secondary" className="ml-auto" disabled={summarizeMutation.isPending} onClick={() => summarizeMutation.mutate()}>
            {summarizeMutation.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            {paper.latest_summary ? "Regenerate AI Summary" : "Generate AI Summary"}
          </Button>
        </div>
        {sumErr && <p className="mt-2 text-xs text-rose-600">{sumErr}</p>}
        <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-navy-900">{paper.title}</h1>
        <p className="mt-2 text-sm text-slate-600">
          {paper.authors.map((a) => a.name).join(", ") || "Authors not listed"} ·{" "}
          {paper.publication_year || "n.d."} · {paper.venue || "Venue unlisted"}
        </p>
        <div className="mt-3 flex flex-wrap gap-4 text-xs font-mono text-slate-500">
          {paper.doi && <span>DOI: {paper.doi}</span>}
          {paper.arxiv_id && <span>arXiv: {paper.arxiv_id}</span>}
          {paper.source_url && (
            <a href={paper.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-academic-600 hover:underline">
              Open Source <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          <Card className="p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-navy-900">Abstract</h2>
              <Button
                size="sm"
                variant="outline"
                disabled={abstractMutation.isPending}
                onClick={() => abstractMutation.mutate()}
              >
                {abstractMutation.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5 text-academic-600" />}
                {paper.abstract ? "Regenerate AI Abstract" : "Generate Abstract with AI"}
              </Button>
            </div>
            {absMsg && (
              <div className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-[11px] font-medium text-amber-800">
                {absMsg}
              </div>
            )}
            {paper.abstract ? (
              <p className="mt-3 font-serif text-[15px] leading-relaxed text-slate-700">{paper.abstract}</p>
            ) : paper.latest_summary?.objective ? (
              <div className="mt-3 space-y-1.5">
                <p className="text-[11px] font-medium text-amber-700">
                  Full abstract was not supplied by the publisher ({paper.source}) — click <strong>Generate Abstract with AI</strong> above or review the objective below:
                </p>
                <p className="font-serif text-[15px] leading-relaxed text-slate-700">
                  {paper.latest_summary.objective}
                </p>
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">
                No abstract was returned by the publisher ({paper.source}). Click <strong>Generate Abstract with AI</strong> to synthesize one from PDF text/metadata, or upload the PDF.
              </p>
            )}
          </Card>

          {paper.latest_summary && (
            <Card className="p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-navy-900">Structured AI Summary</h2>
                <Badge variant="blue">{paper.latest_summary.evidence_basis}</Badge>
              </div>
              <div className="grid gap-4 sm:grid-cols-2 text-xs">
                <div>
                  <span className="font-bold text-navy-900">Objective</span>
                  <p className="mt-1 text-slate-600">{paper.latest_summary.objective}</p>
                </div>
                <div>
                  <span className="font-bold text-navy-900">Methodology</span>
                  <p className="mt-1 text-slate-600">{paper.latest_summary.methodology}</p>
                </div>
                <div>
                  <span className="font-bold text-navy-900">Key Findings</span>
                  <ul className="mt-1 list-disc pl-4 text-slate-600 space-y-1">
                    {paper.latest_summary.key_findings.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </div>
                <div>
                  <span className="font-bold text-navy-900">Limitations</span>
                  <ul className="mt-1 list-disc pl-4 text-slate-600 space-y-1">
                    {paper.latest_summary.limitations.map((l, i) => <li key={i}>{l}</li>)}
                  </ul>
                </div>
              </div>
            </Card>
          )}

          {paper.sections.length > 0 && (
            <Card className="p-6 space-y-4">
              <h2 className="text-base font-bold text-navy-900">Extracted PDF Sections</h2>
              {paper.sections.map((sec) => (
                <div key={sec.id} className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-navy-900">{sec.section_title}</h3>
                    <Badge variant="blue">
                      p. {sec.page_start}{sec.page_end && sec.page_end !== sec.page_start ? `–${sec.page_end}` : ""}
                    </Badge>
                  </div>
                  <p className="mt-2 whitespace-pre-wrap text-xs leading-relaxed text-slate-700">
                    {sec.content.slice(0, 1200)}
                  </p>
                </div>
              ))}
            </Card>
          )}
        </div>

        <div className="space-y-6 lg:col-span-4">
          {/* Citations */}
          <Card className="p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-navy-900">Citation Details</h2>
              <button
                onClick={() => {
                  if (citationText) {
                    navigator.clipboard?.writeText(citationText);
                    setCopiedCite(true);
                    window.setTimeout(() => setCopiedCite(false), 1800);
                  }
                }}
                className="text-[11px] font-semibold text-academic-600 hover:underline"
              >
                {copiedCite ? "Copied!" : "Copy"}
              </button>
            </div>
            <div className="flex gap-1 rounded-xl bg-slate-100 p-1">
              {(["apa", "ieee", "bibtex", "ris"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setCiteTab(t)}
                  className={`flex-1 rounded-lg py-1 text-[11px] font-bold uppercase ${
                    citeTab === t ? "bg-white text-navy-900 shadow-sm" : "text-slate-500"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
            <pre className="whitespace-pre-wrap break-words rounded-xl border border-slate-200 bg-slate-50 p-3 font-mono text-[11px] text-slate-800">
              {citationText}
            </pre>
          </Card>

          {/* Claim Verification */}
          <Card className="p-5 space-y-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              <h2 className="text-sm font-bold text-navy-900">Verify Claim Against Evidence</h2>
            </div>
            <textarea
              rows={3}
              value={claim}
              onChange={(e) => setClaim(e.target.value)}
              placeholder="Paste a statement to check overlap against this paper's extracted text or abstract..."
              className="w-full rounded-xl border border-slate-200 p-2.5 text-xs focus:border-academic-500 focus:outline-none"
            />
            <label className="flex items-center gap-2 text-[11px] text-slate-600 cursor-pointer">
              <input type="checkbox" checked={checkUrl} onChange={(e) => setCheckUrl(e.target.checked)} className="rounded" />
              Also check live source URL accessibility (HTTP HEAD)
            </label>
            <Button
              size="sm"
              className="w-full"
              disabled={verifyMutation.isPending || (!activeProjectId && paper.project_ids.length === 0)}
              onClick={() => verifyMutation.mutate()}
            >
              Run 6-State Citation Audit
            </Button>
            {verifyErr && <p className="text-xs text-rose-600">{verifyErr}</p>}
            {verifyResult && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-navy-900">Status</span>
                  <Badge
                    variant={
                      verifyResult.verification_status === "claim_supported" || verifyResult.verification_status === "source_accessible"
                        ? "emerald"
                        : verifyResult.verification_status === "claim_unsupported"
                          ? "rose"
                          : "amber"
                    }
                  >
                    <CheckCircle2 className="h-3 w-3" /> {verifyResult.verification_status.replace(/_/g, " ")}
                  </Badge>
                </div>
                <p className="text-slate-600">{verifyResult.verification_notes}</p>
                {verifyResult.evidence_excerpt && (
                  <p className="rounded-lg bg-white p-2 font-serif italic text-[11px] text-slate-700 border border-slate-100">
                    “{verifyResult.evidence_excerpt}”
                  </p>
                )}
              </div>
            )}
          </Card>

          {paper.related_papers.length > 0 && (
            <Card className="p-5 space-y-2.5">
              <h2 className="text-sm font-bold text-navy-900">Related Papers</h2>
              {paper.related_papers.map((rel) => (
                <Link key={rel.id} to={`/papers/${rel.id}`} className="block rounded-xl border border-slate-100 bg-slate-50 p-3 hover:bg-slate-100">
                  <p className="text-xs font-semibold text-navy-900">{rel.title}</p>
                  <p className="mt-0.5 text-[10px] text-slate-500">{rel.publication_year || "n.d."} · {rel.source}</p>
                </Link>
              ))}
            </Card>
          )}
        </div>
      </div>
    </PageTransition>
  );
}
