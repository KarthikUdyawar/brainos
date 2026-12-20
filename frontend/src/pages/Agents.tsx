import { useEffect, useState } from "react";
import { api } from "../services/api";
import { Play } from "lucide-react";

export default function Agents() {
  const [agents, setAgents] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [query, setQuery] = useState("");
  const [running, setRunning] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    api.agents().then(setAgents).catch(() => {});
    api.agentTasks().then(setTasks).catch(() => {});
  }, []);

  async function run(agentId: string) {
    if (!query.trim()) return;
    setRunning(agentId);
    setResult(null);
    try {
      const res = await api.executeAgent(agentId, query);
      setResult(res);
      const t = await api.agentTasks();
      setTasks(t);
    } catch (e: any) {
      setResult({ error: e.message });
    } finally {
      setRunning(null);
    }
  }

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Agents</h2>
        <p className="text-zinc-500 text-sm mt-1">Controlled tool-based AI agents</p>
      </div>

      <div className="flex gap-2">
        <input
          className="input flex-1"
          placeholder="What should the agent do?"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {agents.map((a) => (
          <div key={a.id} className="card">
            <div className="flex items-center justify-between">
              <h3 className="font-medium capitalize">{a.name}</h3>
              <span className={`text-xs px-2 py-0.5 rounded ${a.enabled ? "bg-emerald-500/20 text-emerald-400" : "bg-zinc-500/20"}`}>
                {a.enabled ? "enabled" : "disabled"}
              </span>
            </div>
            <p className="text-sm text-zinc-400 mt-2">{a.description}</p>
            <button
              className="btn-primary text-sm mt-3"
              onClick={() => run(a.id)}
              disabled={!!running || !query.trim()}
            >
              <Play size={14} className="inline mr-1" />
              {running === a.id ? "Running…" : "Execute"}
            </button>
          </div>
        ))}
      </div>

      {result && (
        <div className="card">
          <h3 className="font-medium mb-2">Result</h3>
          <pre className="text-xs text-zinc-300 overflow-auto max-h-80 whitespace-pre-wrap">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}

      {tasks.length > 0 && (
        <div>
          <h3 className="font-medium mb-3">Recent Tasks</h3>
          <div className="space-y-1">
            {tasks.slice(0, 10).map((t) => (
              <div key={t.id} className="flex items-center gap-3 text-sm px-3 py-2 rounded-lg bg-surface-50">
                <span className={`w-2 h-2 rounded-full ${
                  t.status === "completed" ? "bg-emerald-400" :
                  t.status === "failed" ? "bg-red-400" : "bg-amber-400"
                }`} />
                <span className="text-zinc-400">{t.task_type}</span>
                <span className="text-zinc-500">{t.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
