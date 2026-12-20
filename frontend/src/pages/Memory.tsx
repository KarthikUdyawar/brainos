import { useEffect, useState } from "react";
import { api } from "../services/api";
import { Check, X, Plus } from "lucide-react";

export default function MemoryPage() {
  const [memories, setMemories] = useState<any[]>([]);
  const [candidates, setCandidates] = useState<any[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [newContent, setNewContent] = useState("");
  const [newCategory, setNewCategory] = useState("knowledge");

  useEffect(() => {
    load();
  }, []);

  async function load() {
    const [m, c] = await Promise.all([
      api.memories().catch(() => []),
      api.candidates().catch(() => []),
    ]);
    setMemories(m);
    setCandidates(c);
  }

  async function addMemory() {
    if (!newContent.trim()) return;
    await api.createMemory({ category: newCategory, content: newContent });
    setNewContent("");
    setShowAdd(false);
    load();
  }

  async function approve(id: string) {
    await api.approveCandidate(id);
    load();
  }

  async function reject(id: string) {
    await api.rejectCandidate(id);
    load();
  }

  async function remove(id: string) {
    await api.deleteMemory(id);
    load();
  }

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-semibold">Memory</h2>
          <p className="text-zinc-500 text-sm mt-1">Persistent personal knowledge</p>
        </div>
        <button className="btn-primary text-sm" onClick={() => setShowAdd(true)}>
          <Plus size={16} className="inline mr-1" /> Add Memory
        </button>
      </div>

      {showAdd && (
        <div className="card space-y-3">
          <select className="input" value={newCategory} onChange={(e) => setNewCategory(e.target.value)}>
            {["profile", "preferences", "projects", "decisions", "knowledge", "tasks", "temporary"].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <textarea
            className="input min-h-[80px]"
            placeholder="Memory content…"
            value={newContent}
            onChange={(e) => setNewContent(e.target.value)}
          />
          <div className="flex gap-2">
            <button className="btn-primary text-sm" onClick={addMemory}>Save</button>
            <button className="btn-ghost text-sm" onClick={() => setShowAdd(false)}>Cancel</button>
          </div>
        </div>
      )}

      {candidates.length > 0 && (
        <div>
          <h3 className="font-medium mb-3 text-amber-400">Pending Review ({candidates.length})</h3>
          <div className="space-y-2">
            {candidates.map((c) => (
              <div key={c.id} className="card flex items-start gap-3">
                <div className="flex-1">
                  <div className="text-xs text-zinc-500 capitalize">{c.category} · confidence {c.confidence}</div>
                  <p className="text-sm mt-1">{c.content}</p>
                </div>
                <button className="btn-ghost text-emerald-400 p-2" onClick={() => approve(c.id)}>
                  <Check size={16} />
                </button>
                <button className="btn-ghost text-red-400 p-2" onClick={() => reject(c.id)}>
                  <X size={16} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div>
        <h3 className="font-medium mb-3">Saved Memories ({memories.length})</h3>
        <div className="space-y-2">
          {memories.length === 0 && (
            <p className="text-zinc-500 text-sm">No memories yet.</p>
          )}
          {memories.map((m) => (
            <div key={m.id} className="card flex items-start gap-3">
              <div className="flex-1">
                <div className="text-xs text-zinc-500 capitalize">{m.category}</div>
                <p className="text-sm mt-1">{m.content}</p>
              </div>
              <button className="btn-ghost text-red-400 text-xs" onClick={() => remove(m.id)}>
                Delete
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
