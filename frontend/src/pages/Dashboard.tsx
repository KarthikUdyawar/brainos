import { useEffect, useState } from "react";
import { api } from "../services/api";
import { Activity, Database, FileText, MessageSquare, Server } from "lucide-react";

export default function Dashboard() {
  const [health, setHealth] = useState<any>(null);
  const [deps, setDeps] = useState<any>(null);
  const [vault, setVault] = useState<any>(null);
  const [stats, setStats] = useState<any>(null);
  const [indexing, setIndexing] = useState(false);

  useEffect(() => {
    load();
  }, []);

  async function load() {
    try {
      const [h, d, v, s] = await Promise.all([
        api.health().catch(() => null),
        api.dependencies().catch(() => null),
        api.vaultStatus().catch(() => null),
        api.documentStats().catch(() => null),
      ]);
      setHealth(h);
      setDeps(d);
      setVault(v);
      setStats(s);
    } catch {}
  }

  async function handleIndex() {
    setIndexing(true);
    try {
      await api.indexVault();
      await load();
    } catch (e: any) {
      alert(e.message);
    } finally {
      setIndexing(false);
    }
  }

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Dashboard</h2>
        <p className="text-zinc-500 text-sm mt-1">System overview and status</p>
      </div>

      {/* Status cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card
          icon={<Server size={20} />}
          title="API"
          value={health?.status === "ok" ? "Healthy" : "—"}
          sub={health?.version ? `v${health.version}` : ""}
        />
        <Card
          icon={<FileText size={20} />}
          title="Documents"
          value={stats?.total ?? "—"}
          sub={stats?.by_type ? Object.entries(stats.by_type).map(([k, v]) => `${k}: ${v}`).join(" · ") : ""}
        />
        <Card
          icon={<Database size={20} />}
          title="Vault"
          value={vault?.connected ? "Connected" : "Not found"}
          sub={vault?.markdown_files != null ? `${vault.markdown_files} notes` : ""}
        />
        <Card
          icon={<Activity size={20} />}
          title="Dependencies"
          value={deps?.status ?? "—"}
          sub={deps?.dependencies?.map((d: any) => d.name).join(", ")}
        />
      </div>

      {/* Dependencies detail */}
      {deps && (
        <div className="card">
          <h3 className="font-medium mb-3">Infrastructure</h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {deps.dependencies?.map((d: any) => (
              <div key={d.name} className="flex items-center gap-2 text-sm">
                <span
                  className={`w-2 h-2 rounded-full ${
                    d.status === "ok" ? "bg-emerald-400" : "bg-red-400"
                  }`}
                />
                <span className="capitalize">{d.name}</span>
                <span className="text-zinc-500">{d.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Quick actions */}
      <div className="card">
        <h3 className="font-medium mb-3">Quick Actions</h3>
        <div className="flex flex-wrap gap-3">
          <button className="btn-primary" onClick={handleIndex} disabled={indexing}>
            {indexing ? "Indexing…" : "Index Vault"}
          </button>
          <a href="/chat" className="btn-ghost border border-surface-300">
            <MessageSquare size={16} className="inline mr-2" />
            Open Chat
          </a>
        </div>
      </div>
    </div>
  );
}

function Card({
  icon,
  title,
  value,
  sub,
}: {
  icon: React.ReactNode;
  title: string;
  value: string | number;
  sub?: string;
}) {
  return (
    <div className="card">
      <div className="flex items-center gap-2 text-zinc-400 text-sm mb-2">
        {icon}
        {title}
      </div>
      <div className="text-2xl font-semibold">{value}</div>
      {sub && <div className="text-xs text-zinc-500 mt-1 truncate">{sub}</div>}
    </div>
  );
}
