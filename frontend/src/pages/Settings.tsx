import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function SettingsPage() {
  const [vault, setVault] = useState<any>(null);
  const [deps, setDeps] = useState<any>(null);

  useEffect(() => {
    api.vaultStatus().then(setVault).catch(() => {});
    api.dependencies().then(setDeps).catch(() => {});
  }, []);

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Settings</h2>
        <p className="text-zinc-500 text-sm mt-1">Configuration overview</p>
      </div>

      <div className="card space-y-3">
        <h3 className="font-medium">Vault</h3>
        <Row label="Connected" value={vault?.connected ? "Yes" : "No"} />
        <Row label="Path" value={vault?.path || "—"} />
        <Row label="Markdown files" value={String(vault?.markdown_files ?? "—")} />
        <Row label="Writable" value={vault?.writable ? "Yes" : "Read-only"} />
      </div>

      <div className="card space-y-3">
        <h3 className="font-medium">Services</h3>
        {deps?.dependencies?.map((d: any) => (
          <Row key={d.name} label={d.name} value={d.status} />
        ))}
      </div>

      <div className="card space-y-2 text-sm text-zinc-400">
        <h3 className="font-medium text-zinc-200">Configuration</h3>
        <p>
          Edit the <code className="text-accent-hover">.env</code> file and restart services to change
          models, chunk sizes, feature flags, and paths.
        </p>
        <p>
          Key variables: <code className="text-xs">LLM_MODEL</code>,{" "}
          <code className="text-xs">EMBEDDING_MODEL</code>,{" "}
          <code className="text-xs">HOST_VAULT_DIR</code>,{" "}
          <code className="text-xs">CHUNK_SIZE</code>
        </p>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-sm">
      <span className="text-zinc-500 capitalize">{label}</span>
      <span className="text-zinc-200 font-mono text-xs">{value}</span>
    </div>
  );
}
