import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { GitBranch, List, Network } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, PageTransition } from "@/components/ui/primitives";
import { useProject } from "@/context/ProjectContext";
import { api } from "@/lib/api";
import type { KnowledgeGraphData, KnowledgeGraphNode } from "@/types/api";

type FilterMode = "all" | "gaps" | "keywords" | "authors";

const COL_STYLE: Record<string, { badge: string; bg: string; border: string; label: string; dot: string }> = {
  author: { badge: "blue", bg: "bg-blue-50", border: "border-blue-200", label: "Authors", dot: "#2563EB" },
  paper: { badge: "navy", bg: "bg-navy-50", border: "border-navy-200", label: "Papers", dot: "#0B1F3A" },
  keyword: { badge: "emerald", bg: "bg-emerald-50", border: "border-emerald-200", label: "Topics / Keywords", dot: "#059669" },
  gap: { badge: "amber", bg: "bg-amber-50", border: "border-amber-200", label: "Suggested Gaps", dot: "#D97706" },
};

export function KnowledgeGraphPage() {
  const { activeProjectId } = useProject();
  const [scope, setScope] = useState<"project" | "all">(activeProjectId ? "project" : "all");
  const [filterMode, setFilterMode] = useState<FilterMode>("all");
  const [maxPapers, setMaxPapers] = useState<number>(6);
  const [viewMode, setViewMode] = useState<"map" | "table">("map");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["knowledge-graph", scope === "project" ? activeProjectId : "all"],
    queryFn: async () =>
      (
        await api.get<KnowledgeGraphData>("/knowledge-graph", {
          params: scope === "project" && activeProjectId ? { project_id: activeProjectId } : {},
        })
      ).data,
  });

  // Clean, spacious left-to-right columns — zero overlapping text!
  const { columns, visibleNodes, visibleEdges, positions, selectedNode, connectedSet } = useMemo(() => {
    const rawNodes = data?.nodes || [];
    const rawEdges = data?.edges || [];

    const papers = rawNodes.filter((n) => n.type === "paper").slice(0, maxPapers);
    const keepPaperIds = new Set(papers.map((p) => p.id));

    const adjEdges = rawEdges.filter((e) => keepPaperIds.has(e.source) || keepPaperIds.has(e.target));
    const relatedIds = new Set<string>(keepPaperIds);
    adjEdges.forEach((e) => {
      relatedIds.add(e.source);
      relatedIds.add(e.target);
    });

    const authors =
      filterMode === "all" || filterMode === "authors"
        ? rawNodes.filter((n) => n.type === "author" && relatedIds.has(n.id)).slice(0, 8)
        : [];
    const keywords =
      filterMode === "all" || filterMode === "keywords"
        ? rawNodes.filter((n) => n.type === "keyword" && relatedIds.has(n.id)).slice(0, 8)
        : [];
    const gaps =
      filterMode === "all" || filterMode === "gaps"
        ? rawNodes.filter((n) => n.type === "gap" && relatedIds.has(n.id)).slice(0, 6)
        : [];

    const cols = [
      { key: "author", items: authors, x: 110 },
      { key: "paper", items: papers, x: 350 },
      { key: "keyword", items: keywords, x: 600 },
      { key: "gap", items: gaps, x: 830 },
    ].filter((c) => c.items.length > 0);

    // Re-space active columns evenly across SVG width 960
    const width = 960;
    const height = 460;
    const pos: Record<string, { x: number; y: number; node: KnowledgeGraphNode }> = {};
    cols.forEach((col, ci) => {
      const colX = cols.length === 1 ? width / 2 : 115 + (ci * (width - 230)) / (cols.length - 1);
      col.x = colX;
      const gapY = (height - 80) / Math.max(col.items.length, 1);
      col.items.forEach((node, ni) => {
        pos[node.id] = {
          x: colX,
          y: 65 + gapY * ni + gapY / 2,
          node,
        };
      });
    });

    const visNodes = cols.flatMap((c) => c.items);
    const visIds = new Set(visNodes.map((n) => n.id));
    const visEdges = rawEdges.filter((e) => visIds.has(e.source) && visIds.has(e.target));

    const selNode = visNodes.find((n) => n.id === selectedId) || null;
    const conn = new Set<string>();
    if (selectedId) {
      conn.add(selectedId);
      visEdges.forEach((e) => {
        if (e.source === selectedId) conn.add(e.target);
        if (e.target === selectedId) conn.add(e.source);
      });
    }

    return {
      columns: cols,
      visibleNodes: visNodes,
      visibleEdges: visEdges,
      positions: pos,
      selectedNode: selNode,
      connectedSet: conn,
    };
  }, [data, filterMode, maxPapers, selectedId]);

  const hasNodes = (data?.nodes.length ?? 0) > 0;

  return (
    <PageTransition className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-navy-900">Research Knowledge Graph</h1>
          <p className="mt-1 text-sm text-slate-500">
            Clean left-to-right flow showing how <strong>Authors → Papers → Topics → Suggested Gaps</strong> connect. Click any card to spotlight its links.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-xl border border-slate-200 bg-white p-1">
            <button
              onClick={() => setViewMode("map")}
              className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold ${viewMode === "map" ? "bg-navy-900 text-white" : "text-slate-600"}`}
            >
              <GitBranch className="h-3.5 w-3.5" /> Visual Map
            </button>
            <button
              onClick={() => setViewMode("table")}
              className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold ${viewMode === "table" ? "bg-navy-900 text-white" : "text-slate-600"}`}
            >
              <List className="h-3.5 w-3.5" /> Table
            </button>
          </div>
          <div className="flex rounded-xl border border-slate-200 bg-white p-1">
            <button
              onClick={() => setScope("project")}
              className={`rounded-lg px-3 py-1 text-xs font-semibold ${scope === "project" ? "bg-navy-900 text-white" : "text-slate-600"}`}
            >
              Active Project
            </button>
            <button
              onClick={() => setScope("all")}
              className={`rounded-lg px-3 py-1 text-xs font-semibold ${scope === "all" ? "bg-navy-900 text-white" : "text-slate-600"}`}
            >
              All Projects
            </button>
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="h-[480px] rounded-2xl skeleton-shimmer" />
      ) : !hasNodes ? (
        <EmptyState
          icon={<Network className="h-6 w-6" />}
          title="No graph entities yet"
          description="Run the pipeline or load one of the 5 Model Samples to explore your structured Knowledge Graph."
          action={
            <div className="flex gap-2">
              <Link to="/samples"><Button variant="secondary">5 Model Samples</Button></Link>
              <Link to="/workspace"><Button variant="outline">Workspace</Button></Link>
            </div>
          }
        />
      ) : (
        <>
          {/* Filter Controls */}
          <Card className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  { id: "all", label: "All Layers" },
                  { id: "gaps", label: "Papers → Gaps" },
                  { id: "keywords", label: "Papers → Topics" },
                  { id: "authors", label: "Authors → Papers" },
                ] as const
              ).map((f) => (
                <button
                  key={f.id}
                  onClick={() => {
                    setFilterMode(f.id);
                    setSelectedId(null);
                  }}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                    filterMode === f.id ? "bg-navy-900 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-2 text-xs text-slate-600">
              <span>Show papers:</span>
              {[4, 6, 10].map((n) => (
                <button
                  key={n}
                  onClick={() => setMaxPapers(n)}
                  className={`rounded-lg px-2.5 py-1 font-mono text-[11px] font-semibold ${
                    maxPapers === n ? "bg-academic-600 text-white" : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {n}
                </button>
              ))}
              {selectedId && (
                <button
                  onClick={() => setSelectedId(null)}
                  className="ml-2 text-xs font-semibold text-academic-600 hover:underline"
                >
                  Clear focus
                </button>
              )}
            </div>
          </Card>

          <div className="grid gap-6 lg:grid-cols-12">
            {viewMode === "map" ? (
              <Card className="overflow-x-auto p-4 lg:col-span-9">
                <svg viewBox="0 0 960 470" className="min-w-[780px] w-full rounded-xl border border-cyan-400/20 bg-[#020d1f]/75">
                  {/* Column Headers */}
                  {columns.map((c) => {
                    const style = COL_STYLE[c.key];
                    return (
                      <text
                        key={c.key}
                        x={c.x}
                        y={28}
                        textAnchor="middle"
                        fontSize={11}
                        fontWeight={700}
                        fill="#67E8F9"
                        className="uppercase tracking-wider"
                      >
                        {style.label} ({c.items.length})
                      </text>
                    );
                  })}

                  {/* Smooth Glowing Curved Edges */}
                  {visibleEdges.map((e, idx) => {
                    const a = positions[e.source];
                    const b = positions[e.target];
                    if (!a || !b) return null;
                    const active = selectedId ? e.source === selectedId || e.target === selectedId : false;
                    const faded = Boolean(selectedId) && !active;
                    const midX = (a.x + b.x) / 2;
                    return (
                      <path
                        key={idx}
                        d={`M ${a.x + 82} ${a.y} C ${midX} ${a.y}, ${midX} ${b.y}, ${b.x - 82} ${b.y}`}
                        fill="none"
                        stroke={active ? "#22D3EE" : "#38BDF8"}
                        strokeWidth={active ? 2.6 : 1.2}
                        strokeOpacity={faded ? 0.12 : active ? 1 : 0.4}
                      />
                    );
                  })}

                  {/* Clean Glowing Pill Nodes */}
                  {visibleNodes.map((node) => {
                    const p = positions[node.id];
                    if (!p) return null;
                    const style = COL_STYLE[node.type] || COL_STYLE.paper;
                    const isSel = selectedId === node.id;
                    const isConnected = selectedId ? connectedSet.has(node.id) : true;
                    const label = node.label.length > 22 ? `${node.label.slice(0, 20)}…` : node.label;
                    const glowColor = node.type === "gap" ? "#F59E0B" : node.type === "keyword" ? "#10B981" : node.type === "author" ? "#0EA5E9" : "#6366F1";
                    return (
                      <g
                        key={node.id}
                        transform={`translate(${p.x - 84}, ${p.y - 17})`}
                        opacity={isConnected ? 1 : 0.22}
                        className="cursor-pointer transition-opacity duration-200"
                        onClick={() => setSelectedId((prev) => (prev === node.id ? null : node.id))}
                      >
                        <rect
                          width={168}
                          height={34}
                          rx={10}
                          fill={isSel ? "#4F46E5" : "rgba(11, 22, 40, 0.94)"}
                          stroke={isSel ? "#E0E7FF" : glowColor}
                          strokeWidth={isSel ? 2.2 : 1.3}
                        />
                        <circle cx={14} cy={17} r={4} fill={isSel ? "#F0F9FF" : glowColor} />
                        <text
                          x={25}
                          y={21}
                          fontSize={10.5}
                          fontWeight={600}
                          fill="#F0F9FF"
                        >
                          {label}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </Card>
            ) : (
              <Card className="overflow-x-auto p-4 lg:col-span-9">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="p-2.5 font-semibold">From</th>
                      <th className="p-2.5 font-semibold">Relation</th>
                      <th className="p-2.5 font-semibold">To</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {visibleEdges.map((e, i) => {
                      const src = positions[e.source]?.node;
                      const dst = positions[e.target]?.node;
                      return (
                        <tr key={i} className="hover:bg-slate-50">
                          <td className="p-2.5 font-medium text-navy-900">{src?.label || e.source}</td>
                          <td className="p-2.5">
                            <Badge variant="slate">{e.relation.replace("_", " ")}</Badge>
                          </td>
                          <td className="p-2.5 text-slate-700">{dst?.label || e.target}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </Card>
            )}

            {/* Node Details Sidebar */}
            <Card className="p-5 lg:col-span-3 space-y-3">
              <h2 className="text-sm font-bold text-navy-900">Selected Item</h2>
              {!selectedNode ? (
                <p className="text-xs leading-relaxed text-slate-500">
                  Click any node in the flow map to highlight its direct connections and view full details here.
                </p>
              ) : (
                <div className="space-y-3 text-xs">
                  <Badge variant="blue" className="capitalize">{selectedNode.type}</Badge>
                  <p className="font-bold text-navy-900 leading-snug">{selectedNode.label}</p>
                  {selectedNode.meta && Object.keys(selectedNode.meta).length > 0 && (
                    <div className="space-y-1 rounded-xl bg-slate-50 p-3 font-mono text-[11px] text-slate-600">
                      {Object.entries(selectedNode.meta).map(([k, v]) =>
                        v ? <div key={k}><span className="text-slate-400">{k}:</span> {String(v)}</div> : null
                      )}
                    </div>
                  )}
                  {selectedNode.type === "paper" && Boolean(selectedNode.meta?.paper_id) && (
                    <Link to={`/papers/${String(selectedNode.meta?.paper_id)}`}>
                      <Button size="sm" variant="secondary" className="w-full">Open Paper Detail →</Button>
                    </Link>
                  )}
                  {selectedNode.type === "gap" && (
                    <Link to="/gaps">
                      <Button size="sm" variant="secondary" className="w-full">Inspect Gaps →</Button>
                    </Link>
                  )}
                </div>
              )}

              <div className="border-t border-slate-100 pt-3 text-[11px] text-slate-500 space-y-1">
                <p className="font-semibold text-navy-900">Graph Summary</p>
                <p>{data?.summary.paper_nodes ?? 0} papers · {data?.summary.author_nodes ?? 0} authors</p>
                <p>{data?.summary.keyword_nodes ?? 0} topics · {data?.summary.gap_nodes ?? 0} suggested gaps</p>
              </div>
            </Card>
          </div>
        </>
      )}
    </PageTransition>
  );
}
