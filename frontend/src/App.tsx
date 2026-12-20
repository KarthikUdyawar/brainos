import { Routes, Route, NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  MessageSquare,
  Search,
  Brain,
  Bot,
  Network,
  Settings,
  FileText,
} from "lucide-react";
import Dashboard from "./pages/Dashboard";
import Chat from "./pages/Chat";
import Knowledge from "./pages/Knowledge";
import MemoryPage from "./pages/Memory";
import Agents from "./pages/Agents";
import Graph from "./pages/Graph";
import SettingsPage from "./pages/Settings";

const nav = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/chat", icon: MessageSquare, label: "AI Chat" },
  { to: "/knowledge", icon: FileText, label: "Knowledge" },
  { to: "/search", icon: Search, label: "Search" },
  { to: "/memory", icon: Brain, label: "Memory" },
  { to: "/agents", icon: Bot, label: "Agents" },
  { to: "/graph", icon: Network, label: "Graph" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

export default function App() {
  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-56 flex-shrink-0 bg-surface-50 border-r border-surface-200 flex flex-col">
        <div className="p-4 border-b border-surface-200">
          <h1 className="text-lg font-semibold tracking-tight">
            <span className="text-accent">Brain</span>OS
          </h1>
          <p className="text-xs text-zinc-500 mt-0.5">Personal AI Brain</p>
        </div>
        <nav className="flex-1 p-2 space-y-0.5 overflow-y-auto">
          {nav.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive
                    ? "bg-accent/15 text-accent-hover"
                    : "text-zinc-400 hover:text-zinc-100 hover:bg-surface-200"
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="p-3 border-t border-surface-200 text-xs text-zinc-600">
          v1.0.0 · Local-first
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/knowledge" element={<Knowledge />} />
          <Route path="/search" element={<Knowledge initialTab="search" />} />
          <Route path="/memory" element={<MemoryPage />} />
          <Route path="/agents" element={<Agents />} />
          <Route path="/graph" element={<Graph />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </main>
    </div>
  );
}
