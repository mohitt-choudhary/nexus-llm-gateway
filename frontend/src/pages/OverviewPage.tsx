import { useEffect, useState } from "react";
import { Activity, AlertCircle, Cpu, RefreshCw } from "lucide-react";
import { fetchExecutionLogs, fetchProviderHealth } from "../services/api";
import type { ExecutionLogEntry, ProviderHealthInfo } from "../types/gateway";

export function OverviewPage() {
  const [health, setHealth] = useState<ProviderHealthInfo[]>([]);
  const [logs, setLogs] = useState<ExecutionLogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    setLoading(true);
    Promise.all([fetchProviderHealth(), fetchExecutionLogs(100)])
      .then(([h, l]) => {
        setHealth(h);
        setLogs(l);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load overview");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const totalRequests = logs.length;
  const okRequests = logs.filter((l) => l.final_status === "success").length;
  const successRate =
    totalRequests > 0 ? ((okRequests / totalRequests) * 100).toFixed(1) : "—";
  const avgLatency =
    totalRequests > 0
      ? Math.round(
          logs.reduce((acc, l) => acc + l.total_duration_ms, 0) / totalRequests
        )
      : null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-white">Gateway Overview</h2>
          <p className="mt-1 text-sm text-slate-400">
            Live observability metrics from gateway execution logs and provider health.
          </p>
        </div>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="h-40 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Recent Requests</span>
              <p className="mt-1 text-2xl font-bold text-white">{totalRequests}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Success Rate</span>
              <p className="mt-1 text-2xl font-bold text-white">
                {successRate === "—" ? "—" : `${successRate}%`}
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Average Latency</span>
              <p className="mt-1 text-2xl font-bold text-white">
                {avgLatency !== null ? `${avgLatency} ms` : "—"}
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <Activity className="h-4 w-4 text-indigo-400" />
              Provider Reliability
            </h3>
            <div className="grid gap-4 md:grid-cols-3">
              {health.map((p) => (
                <div
                  key={p.name}
                  className="rounded-xl border border-slate-800 bg-slate-900/60 p-5"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Cpu className="h-4 w-4 text-indigo-400" />
                      <span className="font-semibold text-white">{p.display_name}</span>
                    </div>
                    <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-300">
                      {p.state}
                    </span>
                  </div>
                  <div className="mt-3 space-y-1 text-xs text-slate-400">
                    <div>
                      Requests: {p.total_requests} ({p.successful_requests} ok /{" "}
                      {p.failed_requests} failed)
                    </div>
                    <div>
                      Avg Latency:{" "}
                      {p.avg_latency_ms !== null ? `${p.avg_latency_ms} ms` : "—"}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
