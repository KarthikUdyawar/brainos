import { useEffect, useState } from "react";
import { api } from "../services/api";
import { Search, FileText } from "lucide-react";

export default function Knowledge({ initialTab = "docs" }: { initialTab?: string }) {
  const [tab, setTab] = useState(initialTab);
  const [docs, setDocs] = useState<any[]>([]);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (tab === "docs") {
      api.documents().then(setDocs).catch(() => {});
    }
  }, [tab]);

  async function doSearch() {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const res = await api.search(query);
      setResults(res.results || []);
    } catch (e: any) {
      alert(e.message);
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Knowledge Base</h2>
        <p className="text-zinc-500 text-sm mt-1">Documents, notes & search</p>
      </div>

      <div className="flex gap-2 border-b border-surface-200 pb-2">
        <button
          className={`px-3 py-1.5 text-sm rounded-lg ${tab === "docs" ? "bg-accent/15 text-accent-hover" : "text-zinc-400"}`}
          onClick={() => setTab("docs")}
        >
          Documents
        </button>
        <button
          className={`px-3 py-1.5 text-sm rounded-lg ${tab === "search" ? "bg-accent/15 text-accent-hover" : "text-zinc-400"}`}
          onClick={() => setTab("search")}
        >
          Search
        </button>
      </div>

      {tab === "docs" && (
        <div className="space-y-2">
          {docs.length === 0 && (
            <p className="text-zinc-500 text-sm">No documents indexed yet. Index your vault from the Dashboard.</p>
          )}
          {docs.map((d) => (
            <div key={d.id} className="card flex items-start gap-3">
              <FileText size={18} className="text-zinc-500 mt-0.5" />
              <div className="min-w-0 flex-1">
                <div className="font-medium text-sm truncate">{d.title || d.filename}</div>
                <div className="text-xs text-zinc-500 truncate">{d.source_path}</div>
                <div className="text-xs text-zinc-600 mt-1">
                  {d.source_type} · {d.status}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "search" && (
        <div className="space-y-4">
          <div className="flex gap-2">
            <input
              className="input flex-1"
              placeholder="Search your knowledge…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && doSearch()}
            />
            <button className="btn-primary" onClick={doSearch} disabled={searching}>
              <Search size={18} />
            </button>
          </div>
          {results.map((r, i) => (
            <div key={i} className="card">
              <div className="flex items-center justify-between">
                <div className="font-medium text-sm">{r.title || r.source_path}</div>
                <span className="text-xs text-zinc-500">score {r.score?.toFixed(3)}</span>
              </div>
              <div className="text-xs text-zinc-500 mt-0.5">{r.source_path}</div>
              <p className="text-sm text-zinc-300 mt-2 leading-relaxed">{r.snippet}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
