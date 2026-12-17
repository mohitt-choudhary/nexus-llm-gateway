import { useEffect, useState } from "react";
import { AlertCircle, BarChart3, RefreshCw } from "lucide-react";
import { fetchUsageSummary } from "../services/api";
import type { UsageSummaryResponse } from "../types/gateway";

export function UsageAnalyticsPage() {
  const [summary, setSummary] = useState<UsageSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = () => {
    setLoading(true);
    fetchUsageSummary()
      .then((data) => {
        setSummary(data);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load usage summary");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadSummary();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-white">Usage & Analytics</h2>
          <p className="mt-1 text-sm text-slate-400">
            Real-time gateway request volume, token consumption, and cache efficiency.
          </p>
        </div>
        <button
          type="button"
          onClick={loadSummary}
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

      {loading || !summary ? (
        <div className="h-48 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Total Requests</span>
              <p className="mt-1 text-2xl font-bold text-white">{summary.total_requests}</p>
              <span className="text-xs text-slate-400">
                {summary.successful_requests} ok / {summary.failed_requests} failed
              </span>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Total Tokens</span>
              <p className="mt-1 text-2xl font-bold text-white">{summary.total_tokens}</p>
              <span className="text-xs text-slate-400">
                {summary.prompt_tokens} in / {summary.completion_tokens} out
              </span>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Cache Hit Ratio</span>
              <p className="mt-1 text-2xl font-bold text-white">
                {(summary.cache_hit_ratio * 100).toFixed(1)}%
              </p>
              <span className="text-xs text-slate-400">
                {summary.cache_hits} hits / {summary.cache_misses} misses
              </span>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <span className="text-xs text-slate-400">Estimated Cost</span>
              <p className="mt-1 text-2xl font-bold text-white">
                {summary.estimated_cost_usd !== null
                  ? `$${summary.estimated_cost_usd.toFixed(4)}`
                  : "N/A"}
              </p>
              <span className="text-xs text-slate-400">Requires pricing metadata</span>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
                <BarChart3 className="h-4 w-4 text-indigo-400" />
                Provider / Model Breakdown
              </h3>
              {summary.breakdown.length === 0 ? (
                <p className="text-xs text-slate-500">No usage recorded yet.</p>
              ) : (
                <div className="space-y-2">
                  {summary.breakdown.map((b) => (
                    <div
                      key={`${b.provider}-${b.model}`}
                      className="flex items-center justify-between rounded bg-slate-950/70 px-3 py-2 text-xs"
                    >
                      <span className="font-mono text-slate-200">
                        {b.provider} / {b.model}
                      </span>
                      <span className="text-slate-400">
                        {b.requests} req · {b.total_tokens} tok
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
              <h3 className="mb-3 text-sm font-semibold text-white">Daily Usage</h3>
              {summary.daily.length === 0 ? (
                <p className="text-xs text-slate-500">No daily data yet.</p>
              ) : (
                <div className="space-y-2">
                  {summary.daily.map((d) => (
                    <div
                      key={d.date}
                      className="flex items-center justify-between rounded bg-slate-950/70 px-3 py-2 text-xs"
                    >
                      <span className="font-mono text-slate-200">{d.date}</span>
                      <span className="text-slate-400">
                        {d.total_requests} req ({d.successful_requests} ok) · {d.total_tokens} tok
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
