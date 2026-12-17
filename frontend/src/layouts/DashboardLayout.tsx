import { useState } from "react";
import type { ReactNode } from "react";
import {
  Activity,
  BarChart3,
  Cpu,
  GitBranch,
  KeyRound,
  LayoutDashboard,
  Menu,
  ScrollText,
  Settings,
  X,
} from "lucide-react";
import type { GatewayInfo, NavSection } from "../types/gateway";

interface DashboardLayoutProps {
  activeSection: NavSection;
  onSelectSection: (section: NavSection) => void;
  gatewayInfo: GatewayInfo | null;
  isHealthy: boolean | null;
  children: ReactNode;
}

const NAV_ITEMS: { id: NavSection; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "providers", label: "Providers", icon: Cpu },
  { id: "routing", label: "Routing", icon: GitBranch },
  { id: "api-keys", label: "API Keys", icon: KeyRound },
  { id: "request-logs", label: "Request Logs", icon: ScrollText },
  { id: "usage-analytics", label: "Usage & Analytics", icon: BarChart3 },
  { id: "settings", label: "Settings", icon: Settings },
];

export function DashboardLayout({
  activeSection,
  onSelectSection,
  gatewayInfo,
  isHealthy,
  children,
}: DashboardLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const activeLabel =
    NAV_ITEMS.find((item) => item.id === activeSection)?.label ?? "Overview";

  return (
    <div className="flex min-h-screen bg-slate-950 text-slate-100">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-64 flex-col border-r border-slate-800 bg-slate-900 transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 font-bold text-white">
              N
            </div>
            <div>
              <span className="text-sm font-bold tracking-wider text-white">
                NEXUS
              </span>
              <p className="text-[10px] uppercase tracking-widest text-slate-400">
                LLM Gateway
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeSection === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelectSection(item.id);
                  setSidebarOpen(false);
                }}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-600/15 text-indigo-400"
                    : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-100"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-800 p-4 text-xs text-slate-400">
          <div className="flex items-center justify-between">
            <span>Version</span>
            <span className="font-mono text-slate-300">
              {gatewayInfo?.version ?? "0.1.0"}
            </span>
          </div>
          <div className="mt-1 flex items-center justify-between">
            <span>Environment</span>
            <span className="font-mono text-slate-300">
              {gatewayInfo?.environment ?? "development"}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        <header className="flex h-16 items-center justify-between border-b border-slate-800 bg-slate-900/50 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
              aria-label="Open sidebar"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-lg font-semibold text-white">{activeLabel}</h1>
          </div>

          <div className="flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs">
            <Activity
              className={`h-3.5 w-3.5 ${
                isHealthy === true
                  ? "text-emerald-400"
                  : isHealthy === false
                    ? "text-rose-400"
                    : "text-slate-400"
              }`}
            />
            <span className="text-slate-300">
              {isHealthy === true
                ? "Gateway Online"
                : isHealthy === false
                  ? "Gateway Offline"
                  : "Checking..."}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
