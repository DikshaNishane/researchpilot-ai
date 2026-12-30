import React, { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bot, Loader2, Send, Sparkles, User } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api, getApiErrorMessage } from "@/lib/api";

interface SourceRef {
  index: number;
  paper_id: string;
  paper_title: string;
  page_number?: number | null;
  section_title?: string | null;
  excerpt: string;
  score: number;
}

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  sources?: SourceRef[];
  provider?: string;
  model?: string;
  used_fallback?: boolean;
}

const STARTER_PROMPTS = [
  "Compare the main methodologies across the papers in this project.",
  "What datasets and evaluation metrics are most commonly reported?",
  "What key limitations or open research gaps appear across these papers?",
  "Suggest 3 concrete research questions grounded in this evidence.",
];

export function CopilotPage() {
  const { activeProject, activeProjectId } = useProject();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);

  const askMutation = useMutation({
    mutationFn: async (question: string) =>
      (
        await api.post("/copilot/ask", {
          project_id: activeProjectId,
          question,
          top_k: 6,
        })
      ).data,
    onSuccess: (res) => {
      setError(null);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          sources: res.sources,
          provider: res.provider,
          model: res.model,
          used_fallback: res.used_fallback,
        },
      ]);
    },
    onError: (err) => setError(getApiErrorMessage(err)),
  });

  const submit = (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || askMutation.isPending) return;
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    askMutation.mutate(trimmed);
  };

  if (!activeProjectId || !activeProject) {
    return (
      <PageTransition>
        <EmptyState
          icon={<Bot className="h-6 w-6" />}
          title="Select a project to chat with your evidence"
          description="Create a project or load one of the 5 Model Samples first so Copilot can retrieve real passages from your library."
          action={<Link to="/samples"><Button>Browse 5 Model Samples</Button></Link>}
        />
      </PageTransition>
    );
  }

  return (
    <PageTransition className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Research Q&amp;A Copilot</h1>
          <p className="mt-1 text-sm text-slate-500">
            Ask natural-language questions grounded strictly in your active project&apos;s indexed papers &amp; PDFs.
          </p>
        </div>
        <Badge variant="navy">{activeProject.paper_count} indexed paper(s)</Badge>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">{error}</div>
      )}

      <Card className="flex min-h-[480px] flex-col overflow-hidden">
        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {messages.length === 0 ? (
            <div className="mx-auto max-w-2xl py-8 text-center">
              <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-navy-900 text-white">
                <Sparkles className="h-6 w-6" />
              </div>
              <h2 className="text-lg font-bold text-navy-900">Ask anything about your literature corpus</h2>
              <p className="mt-1 text-xs text-slate-500">
                Every answer retrieves top RAG passages and cites inline sources like <code className="font-mono">[1] [2]</code>.
              </p>
              <div className="mt-5 grid gap-2 sm:grid-cols-2 text-left">
                {STARTER_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => submit(p)}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs font-medium text-navy-900 hover:border-academic-500 hover:bg-blue-50/50 transition-colors"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, idx) => (
              <div key={idx} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                {m.role === "assistant" && (
                  <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-white">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-3xl rounded-2xl p-4 text-sm leading-relaxed ${
                    m.role === "user"
                      ? "bg-navy-900 text-white"
                      : "border border-slate-200 bg-slate-50/80 text-slate-800"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{m.content}</div>
                  {m.provider && m.provider !== "none" && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      <Badge variant="blue">{m.provider}:{m.model}</Badge>
                      {m.used_fallback && <Badge variant="amber">Failover used</Badge>}
                    </div>
                  )}
                  {m.sources && m.sources.length > 0 && (
                    <div className="mt-3 space-y-1.5 border-t border-slate-200 pt-3">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                        Cited Evidence Passages
                      </p>
                      {m.sources.map((s) => (
                        <Link
                          key={s.index}
                          to={`/papers/${s.paper_id}`}
                          className="block rounded-xl border border-slate-200 bg-white px-3 py-2 text-[11px] hover:border-academic-500"
                        >
                          <span className="font-mono font-bold text-academic-600">[{s.index}]</span>{" "}
                          <span className="font-semibold text-navy-900">{s.paper_title}</span>{" "}
                          <span className="font-mono text-slate-400">
                            · {s.page_number ? `p. ${s.page_number}` : s.section_title || "Abstract"} · score {s.score.toFixed(2)}
                          </span>
                          <p className="mt-0.5 line-clamp-2 font-serif italic text-slate-600">{s.excerpt}</p>
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
                {m.role === "user" && (
                  <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-navy-900">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))
          )}
          {askMutation.isPending && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-academic-600" />
              Retrieving RAG passages and synthesizing grounded answer...
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit(input);
          }}
          className="flex gap-2 border-t border-slate-200 bg-white p-4"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question grounded in your project papers..."
            className="flex-1 rounded-xl border border-slate-200 px-4 py-2.5 text-sm focus:border-academic-500 focus:outline-none"
          />
          <Button type="submit" disabled={askMutation.isPending || !input.trim()}>
            <Send className="h-4 w-4" /> Ask
          </Button>
        </form>
      </Card>
    </PageTransition>
  );
}
