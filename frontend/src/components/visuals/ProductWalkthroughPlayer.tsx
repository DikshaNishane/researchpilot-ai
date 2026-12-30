import React, { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  CheckCircle2,
  Compass,
  FileSearch,
  FileText,
  GitCompare,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

interface Chapter {
  id: string;
  label: string;
  durationSec: number;
  icon: React.ReactNode;
  badge: string;
  title: string;
  subtitle: string;
  visualType: "topic" | "retrieval" | "agents" | "gaps" | "report";
}

const CHAPTERS: Chapter[] = [
  {
    id: "topic",
    label: "01 · Topic Analysis",
    durationSec: 5,
    icon: <Compass className="h-4 w-4" />,
    badge: "ILLUSTRATIVE WALKTHROUGH",
    title: "Decomposing a Research Topic into Structured Queries",
    subtitle: "The Topic Analysis & Search Strategy agents refine scope, extract key concepts, and generate targeted queries for academic APIs.",
    visualType: "topic",
  },
  {
    id: "retrieval",
    label: "02 · Multi-Source Search",
    durationSec: 5,
    icon: <FileSearch className="h-4 w-4" />,
    badge: "ILLUSTRATIVE WALKTHROUGH",
    title: "OpenAlex, Crossref, arXiv & PDF Ingestion",
    subtitle: "Source-specific adapters fetch real metadata, deduplicate via DOI and normalized title, and preserve page numbers in chunked RAG storage.",
    visualType: "retrieval",
  },
  {
    id: "agents",
    label: "03 · LangGraph Agents",
    durationSec: 5,
    icon: <GitCompare className="h-4 w-4" />,
    badge: "ILLUSTRATIVE WALKTHROUGH",
    title: "14 Specialised Agents with Conditional Routing",
    subtitle: "Typed state transitions coordinate screening, summarization, methodology comparison, citation checks, and quality review.",
    visualType: "agents",
  },
  {
    id: "gaps",
    label: "04 · Gap Suggestions",
    durationSec: 5,
    icon: <Sparkles className="h-4 w-4" />,
    badge: "ILLUSTRATIVE WALKTHROUGH",
    title: "Evidence-Backed Gap Suggestions with Caveats",
    subtitle: "Every suggested gap links supporting passages and flags coverage limits—never claiming unproven novelty.",
    visualType: "gaps",
  },
  {
    id: "report",
    label: "05 · Verify & Export",
    durationSec: 5,
    icon: <FileText className="h-4 w-4" />,
    badge: "ILLUSTRATIVE WALKTHROUGH",
    title: "Human Approval, Citation Audit & Multi-Format Export",
    subtitle: "Edit your review prose, approve conclusions, and export formatted PDF, DOCX, BibTeX, RIS, or CSV matrices.",
    visualType: "report",
  },
];

/**
 * Interactive Product Walkthrough Video Player.
 * Clearly labeled as an illustrative workflow animation (never mixed with real user data).
 */
export function ProductWalkthroughPlayer() {
  const [chapterIdx, setChapterIdx] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [speed, setSpeed] = useState<1 | 1.5 | 2>(1);
  const [progress, setProgress] = useState(0);

  const chapter = CHAPTERS[chapterIdx];

  useEffect(() => {
    if (!playing) return;
    const intervalMs = 60;
    const step = (intervalMs / (chapter.durationSec * 1000)) * 100 * speed;
    const timer = window.setInterval(() => {
      setProgress((prev) => {
        if (prev + step >= 100) {
          setChapterIdx((c) => (c + 1) % CHAPTERS.length);
          return 0;
        }
        return prev + step;
      });
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [playing, speed, chapter.durationSec]);

  const jumpTo = (idx: number) => {
    setChapterIdx(idx);
    setProgress(0);
  };

  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200/90 bg-white shadow-elevated">
      {/* Top chrome bar mimicking studio video frame */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 bg-slate-50/90 px-5 py-3">
        <div className="flex items-center gap-2.5">
          <div className="flex gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          </div>
          <span className="ml-2 font-mono text-[11px] font-medium text-slate-500">
            researchpilot-workflow-demo.mp4
          </span>
        </div>
        <span className="rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-[10px] font-semibold tracking-wider text-blue-700">
          {chapter.badge}
        </span>
      </div>

      {/* Animated stage */}
      <div className="relative min-h-[340px] bg-gradient-to-br from-white via-slate-50/70 to-blue-50/40 p-6 md:p-10">
        <AnimatePresence mode="wait">
          <motion.div
            key={chapter.id}
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -14 }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
            className="grid items-center gap-8 md:grid-cols-12"
          >
            <div className="md:col-span-5">
              <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-navy-900 text-white shadow-sm">
                {chapter.icon}
              </div>
              <p className="font-mono text-xs font-semibold uppercase tracking-wider text-academic-600">
                Scene {chapterIdx + 1} / {CHAPTERS.length}
              </p>
              <h3 className="mt-2 text-2xl font-bold tracking-tight text-navy-900">
                {chapter.title}
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-slate-600">
                {chapter.subtitle}
              </p>
            </div>

            <div className="md:col-span-7">
              {chapter.visualType === "topic" && (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
                  <div className="mb-3 text-xs font-semibold text-slate-500">EXAMPLE RESEARCH TOPIC INPUT</div>
                  <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-3 font-mono text-xs text-navy-900">
                    “Agentic AI for Autonomous Educational Course Generation”
                  </div>
                  <div className="mt-4 grid gap-2 sm:grid-cols-3">
                    {["curriculum synthesis", "multi-agent pedagogy", "rubric evaluation"].map((kw, i) => (
                      <motion.div
                        key={kw}
                        initial={{ opacity: 0, scale: 0.92 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ delay: 0.2 + i * 0.15 }}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-center text-xs font-medium text-navy-800"
                      >
                        {kw}
                      </motion.div>
                    ))}
                  </div>
                </div>
              )}

              {chapter.visualType === "retrieval" && (
                <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
                  {[
                    { name: "OpenAlex API", desc: "Metadata + inverted-index abstracts + OA status" },
                    { name: "Crossref API", desc: "DOI resolution, venues, author affiliations" },
                    { name: "arXiv Atom Feed", desc: "Preprints, categories, open-access PDF links" },
                    { name: "PyMuPDF Upload", desc: "Page-numbered sections + SHA-256 deduplication" },
                  ].map((src, i) => (
                    <motion.div
                      key={src.name}
                      initial={{ opacity: 0, x: 18 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.12 + i * 0.12 }}
                      className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/80 px-4 py-2.5"
                    >
                      <div>
                        <div className="text-xs font-semibold text-navy-900">{src.name}</div>
                        <div className="text-[11px] text-slate-500">{src.desc}</div>
                      </div>
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    </motion.div>
                  ))}
                </div>
              )}

              {chapter.visualType === "agents" && (
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
                  <img
                    src="/assets/workflow-architecture.jpg"
                    alt="Multi-agent workflow pipeline diagram"
                    className="h-56 w-full object-cover"
                  />
                  <div className="flex flex-wrap gap-1.5 border-t border-slate-100 px-4 py-3">
                    {["Topic", "Strategy", "Retrieve", "Screen", "PDF", "Summarize", "Compare", "Gaps", "Verify", "Review"].map((a, i) => (
                      <motion.span
                        key={a}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: i * 0.08 }}
                        className="rounded-md bg-navy-50 px-2 py-0.5 font-mono text-[10px] font-semibold text-navy-800"
                      >
                        {a}
                      </motion.span>
                    ))}
                  </div>
                </div>
              )}

              {chapter.visualType === "gaps" && (
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
                  <img
                    src="/assets/gap-discovery.jpg"
                    alt="Research gap discovery illustration"
                    className="h-44 w-full object-cover"
                  />
                  <div className="border-t border-amber-200 bg-amber-50/70 px-4 py-3 text-xs text-amber-900">
                    <strong>Transparent Scope:</strong> AI-suggested gaps link exact retrieved passages and page references, explicitly marked as suggestions rather than proven discoveries.
                  </div>
                </div>
              )}

              {chapter.visualType === "report" && (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
                  <div className="mb-4 flex items-center gap-2 text-emerald-700">
                    <ShieldCheck className="h-5 w-5" />
                    <span className="text-xs font-semibold uppercase tracking-wide">Human Approval Gate Ready</span>
                  </div>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {[
                      { fmt: "PDF", desc: "Formatted Review" },
                      { fmt: "DOCX", desc: "Editable Word" },
                      { fmt: "BibTeX", desc: "LaTeX Citations" },
                      { fmt: "RIS / CSV", desc: "Reference & Matrix" },
                    ].map((ex, i) => (
                      <motion.div
                        key={ex.fmt}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.1 + i * 0.1 }}
                        className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-center"
                      >
                        <div className="font-mono text-sm font-bold text-navy-900">{ex.fmt}</div>
                        <div className="mt-0.5 text-[11px] text-slate-500">{ex.desc}</div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        </AnimatePresence>
      </div>

      {/* Video controls & chapter timeline */}
      <div className="border-t border-slate-200/80 bg-white px-5 py-3.5">
        <div className="mb-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
          <motion.div
            className="h-full rounded-full bg-gradient-to-r from-navy-900 to-academic-500"
            style={{ width: `${((chapterIdx + progress / 100) / CHAPTERS.length) * 100}%` }}
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPlaying((p) => !p)}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-navy-900 text-white hover:bg-navy-800 transition-colors"
              aria-label={playing ? "Pause walkthrough" : "Play walkthrough"}
            >
              {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5 ml-0.5" />}
            </button>
            <button
              onClick={() => {
                setChapterIdx(0);
                setProgress(0);
                setPlaying(true);
              }}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
              aria-label="Restart walkthrough"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => setSpeed((s) => (s === 1 ? 1.5 : s === 1.5 ? 2 : 1))}
              className="rounded-lg border border-slate-200 px-2 py-1 font-mono text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
            >
              {speed}x
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {CHAPTERS.map((c, idx) => (
              <button
                key={c.id}
                onClick={() => jumpTo(idx)}
                className={`rounded-lg px-2.5 py-1 text-[11px] font-medium transition-all ${
                  idx === chapterIdx
                    ? "bg-navy-900 text-white shadow-sm"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {c.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
