import React from "react";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  Database,
  FileSearch,
  GitBranch,
  Layers,
  ShieldCheck,
  Sparkles,
  Workflow,
} from "lucide-react";
import { Link } from "react-router-dom";
import { BrandLogo } from "@/components/layout/AppShell";
import { ProductWalkthroughPlayer } from "@/components/visuals/ProductWalkthroughPlayer";
import { ResearchNetworkCanvas } from "@/components/visuals/ResearchNetworkCanvas";
import { Badge, Button, Card } from "@/components/ui/primitives";

const FEATURES = [
  {
    icon: FileSearch,
    title: "Real Academic API Retrieval",
    desc: "Source-specific adapters for OpenAlex, Crossref, and arXiv with DOI and normalized-title deduplication.",
  },
  {
    icon: Workflow,
    title: "LangGraph 14-Agent System",
    desc: "Stateful multi-agent orchestration covering topic scoping, screening, summarization, comparison, gap suggestion, and QA.",
  },
  {
    icon: Database,
    title: "Page-Anchored Hybrid RAG",
    desc: "PyMuPDF extraction keeps exact page numbers and section headings for cosine + BM25 evidence retrieval.",
  },
  {
    icon: ShieldCheck,
    title: "Citation Verification Engine",
    desc: "Checks DOI/metadata completeness and lexical overlap against stored chunks. Flags unverified claims clearly.",
  },
  {
    icon: Sparkles,
    title: "Evidence-Backed Gap Discovery",
    desc: "Categorizes methodological, empirical, theoretical, contextual, and evaluation gaps with explicit coverage caveats.",
  },
  {
    icon: BookOpenCheck,
    title: "Editable Review & Multi-Export",
    desc: "Versioned literature review editor with human approval gates exporting PDF, DOCX, BibTeX, RIS, and CSV.",
  },
];

const STACK = [
  "React + TypeScript",
  "Framer Motion",
  "Tailwind CSS",
  "Recharts",
  "FastAPI (Python)",
  "LangGraph",
  "SQLAlchemy + Alembic",
  "PostgreSQL / pgvector",
  "PyMuPDF",
  "OpenAlex · Crossref · arXiv",
  "Gemini · Groq · OpenRouter",
];

export function LandingPage() {
  return (
    <div className="min-h-screen bg-transparent text-sky-50">
      {/* Top Horizontal Public Navigation Bar */}
      <header className="glass-nav sticky top-0 z-40 border-b border-slate-200/80">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <BrandLogo />
          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex">
            <a href="#walkthrough" className="hover:text-navy-900 transition-colors">
              Video Walkthrough
            </a>
            <a href="#features" className="hover:text-navy-900 transition-colors">
              Capabilities
            </a>
            <a href="#workflow" className="hover:text-navy-900 transition-colors">
              Architecture
            </a>
            <a href="#stack" className="hover:text-navy-900 transition-colors">
              Stack
            </a>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link to="/login">
              <Button variant="ghost" size="sm">
                Sign in
              </Button>
            </Link>
            <Link to="/register">
              <Button variant="primary" size="sm">
                Launch Workspace <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section with Animated Canvas + Generated Editorial Illustration */}
      <section className="relative overflow-hidden border-b border-slate-200/70 academic-grid-bg">
        <ResearchNetworkCanvas className="absolute inset-0 opacity-85" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:py-24">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            className="lg:col-span-6"
          >
            <Badge variant="blue" className="mb-5 px-3 py-1">
              <Layers className="h-3 w-3" /> Multi-Agent Research Intelligence Platform
            </Badge>
            <h1 className="text-4xl font-extrabold tracking-tight text-sky-50 sm:text-5xl lg:leading-[1.1]">
              Evidence-Grounded Literature Reviews &amp;{" "}
              <span className="gradient-text-cyan drop-shadow-[0_0_24px_rgba(34,211,238,0.35)]">Gap Discovery</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Retrieve real academic metadata from OpenAlex, Crossref, and arXiv, extract page-anchored PDF passages, orchestrate 14 specialised LangGraph agents, verify citations, and export publication-ready reports—with zero fabricated data.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/register">
                <Button size="lg" variant="primary">
                  Start a Research Project <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <a href="#walkthrough">
                <Button size="lg" variant="outline">
                  Watch Interactive Walkthrough
                </Button>
              </a>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Real Academic APIs
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Prompt-Injection Hardened
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Human Approval Gates
              </span>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.65, delay: 0.12 }}
            className="lg:col-span-6"
          >
            <div className="animate-subtle-float overflow-hidden rounded-3xl border border-slate-200/90 bg-white p-2 shadow-elevated">
              <img
                src="/assets/hero-research-graph.jpg"
                alt="ResearchPilot AI structured literature graph"
                className="w-full rounded-2xl object-cover"
              />
            </div>
          </motion.div>
        </div>
      </section>

      {/* Interactive Product Walkthrough Video Player */}
      <section id="walkthrough" className="bg-slate-50/70 py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="mb-10 text-center">
            <Badge variant="navy" className="mb-3">Interactive Product Demo</Badge>
            <h2 className="text-3xl font-bold tracking-tight text-navy-900">
              Watch the End-to-End Agentic Workflow
            </h2>
            <p className="mx-auto mt-3 max-w-2xl text-sm text-slate-600">
              An illustrative chapter-by-chapter motion walkthrough showing how topics move through retrieval, RAG indexing, multi-agent analysis, gap suggestions, and report exports.
            </p>
          </div>
          <ProductWalkthroughPlayer />
        </div>
      </section>

      {/* Features Bento */}
      <section id="features" className="border-t border-slate-200/70 bg-white py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-12 max-w-2xl">
            <Badge variant="blue" className="mb-3">Platform Engineering</Badge>
            <h2 className="text-3xl font-bold tracking-tight text-navy-900">
              Built for Serious Scholars, Faculty &amp; AI Engineers
            </h2>
            <p className="mt-3 text-sm text-slate-600">
              Every statistic in your workspace reflects real database records. If no LLM key is configured, AI synthesis steps transparently inform you instead of simulating results.
            </p>
          </div>
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(({ icon: Icon, title, desc }, i) => (
              <motion.div
                key={title}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{ delay: i * 0.05, duration: 0.35 }}
              >
                <Card className="h-full p-6 hover:shadow-elevated">
                  <div className="mb-4 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-navy-900 text-white">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-bold text-navy-900">{title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">{desc}</p>
                </Card>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Architecture Visual Section */}
      <section id="workflow" className="border-t border-slate-200/70 bg-slate-50/70 py-20">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <Badge variant="emerald" className="mb-3">
              <GitBranch className="h-3 w-3" /> Transparent Architecture
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight text-navy-900">
              14 Specialised Agents Coordinated via LangGraph
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Conditional routing protects against empty search results or missing credentials. Uploaded PDFs are wrapped as untrusted source content before entering any model prompt.
            </p>
            <div className="mt-6 grid grid-cols-2 gap-2.5 text-xs font-medium text-navy-900">
              {[
                "1. Topic Analysis Agent",
                "2. Search Strategy Agent",
                "3. Paper Retrieval Agent",
                "4. Paper Screening Agent",
                "5. PDF Processing Agent",
                "6. Research Summarization",
                "7. Methodology Analysis",
                "8. Comparison Agent",
                "9. Gap Discovery Agent",
                "10. Research Question Agent",
                "11. Citation Verification",
                "12. Literature Review Agent",
                "13. Quality Reviewer Agent",
                "14. Report Generation Agent",
              ].map((step) => (
                <div key={step} className="rounded-xl border border-slate-200 bg-white px-3 py-2 shadow-sm">
                  {step}
                </div>
              ))}
            </div>
          </div>
          <div className="space-y-4">
            <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white p-2 shadow-card">
              <img
                src="/assets/workflow-architecture.jpg"
                alt="Multi-agent architecture pipeline"
                className="w-full rounded-2xl object-cover"
              />
            </div>
            <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white p-2 shadow-card">
              <img
                src="/assets/gap-discovery.jpg"
                alt="Evidence synthesis and gap discovery"
                className="w-full rounded-2xl object-cover"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Tech Stack */}
      <section id="stack" className="border-t border-slate-200/70 bg-white py-14">
        <div className="mx-auto max-w-7xl px-4 text-center sm:px-6">
          <p className="mb-5 font-mono text-xs font-semibold uppercase tracking-widest text-slate-500">
            Production Technology Stack
          </p>
          <div className="flex flex-wrap justify-center gap-2.5">
            {STACK.map((item) => (
              <span
                key={item}
                className="rounded-full border border-slate-200 bg-slate-50 px-4 py-1.5 text-xs font-semibold text-navy-900"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* CTA & Footer */}
      <footer className="border-t border-slate-200 bg-navy-950 py-14 text-slate-300">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-6 px-4 sm:flex-row sm:items-center sm:px-6">
          <div>
            <p className="text-lg font-bold text-white">ResearchPilot AI</p>
            <p className="mt-1 text-xs text-slate-400">
              Multi-Agent Research Intelligence Platform for Automated Literature Review, Evidence Synthesis, and Research Gap Discovery.
            </p>
          </div>
          <Link to="/register">
            <Button variant="secondary" size="md">
              Create Researcher Account <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </footer>
    </div>
  );
}
