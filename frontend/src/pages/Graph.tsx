import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Graph() {
  const [graph, setGraph] = useState<{ nodes: any[]; edges: any[] } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.graph()
      .then(setGraph)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-6 text-zinc-500">Loading graph…</div>;
  }

  const nodes = graph?.nodes || [];
  const edges = graph?.edges || [];

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Knowledge Graph</h2>
        <p className="text-zinc-500 text-sm mt-1">
          {nodes.length} nodes · {edges.length} edges
        </p>
      </div>

      <div className="card">
        <h3 className="font-medium mb-3">Nodes</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-96 overflow-y-auto">
          {nodes.map((n) => (
            <div key={n.id} className="text-sm px-3 py-2 rounded-lg bg-surface-100">
              <div className="font-medium truncate">{n.label}</div>
              <div className="text-xs text-zinc-500 truncate">{n.path}</div>
              {n.tags?.length > 0 && (
                <div className="flex gap-1 mt-1 flex-wrap">
                  {n.tags.slice(0, 5).map((t: string) => (
                    <span key={t} className="text-xs bg-accent/20 text-accent-hover px-1.5 py-0.5 rounded">
                      #{t}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
          {nodes.length === 0 && (
            <p className="text-zinc-500 text-sm col-span-2">
              No nodes yet. Index your vault first, then rebuild the graph.
            </p>
          )}
        </div>
      </div>

      <div className="card">
        <h3 className="font-medium mb-3">Relationships</h3>
        <div className="space-y-1 max-h-64 overflow-y-auto">
          {edges.slice(0, 50).map((e, i) => {
            const src = nodes.find((n) => n.id === e.source);
            const tgt = nodes.find((n) => n.id === e.target);
            return (
              <div key={i} className="text-sm text-zinc-400">
                <span className="text-zinc-200">{src?.label || e.source.slice(0, 8)}</span>
                <span className="mx-2 text-zinc-600">—{e.type}→</span>
                <span className="text-zinc-200">{tgt?.label || e.target.slice(0, 8)}</span>
              </div>
            );
          })}
          {edges.length === 0 && (
            <p className="text-zinc-500 text-sm">No relationships extracted yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
