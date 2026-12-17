import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, RefreshCw, ScrollText, XCircle } from "lucide-react";
import { fetchExecutionLogs } from "../services/api";
import type { ExecutionLogEntry } from "../types/gateway";

export function RequestLogsPage() {
  const [logs, setLogs] = useState<ExecutionLogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = () => {
    setLoading(true);
    fetchExecutionLogs(50)
      .then((data) => {
        setLogs(data);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load logs");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadLogs();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-white">Request Logs</h2>
          <p className="mt-1 text-sm text-slate-400">
            Execution traces, retry attempts, and automatic provider fallback events.
          </p>
        </div>
        <button
          type="button"
          onClick={loadLogs}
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
        <div className="h-48 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60" />
      ) : logs.length === 0 ? (
        <div className="flex items-center gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-400">
          <ScrollText className="h-5 w-5 text-slate-500" />
          <span>No execution logs recorded yet. Send a prompt in the Playground to see traces.</span>
        </div>
      ) : (
        <div className="space-y-3">
          {logs.map((log) => (
            <div
              key={log.request_id}
              className="space-y-3 rounded-xl border border-slate-800 bg-slate-900/60 p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  {log.final_status === "success" ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  ) : (
                    <XCircle className="h-4 w-4 text-rose-400" />
                  )}
                  <span className="font-mono text-xs text-slate-300">
                    {log.request_id}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-400">
                  <span>{log.attempt_count} attempt(s)</span>
                  <span>{log.total_duration_ms} ms</span>
                  {log.fallback_occurred && (
                    <span className="rounded bg-amber-500/10 px-2 py-0.5 font-medium text-amber-400">
                      Fallback
                    </span>
                  )}
                </div>
              </div>

              <div className="grid gap-2 text-xs text-slate-400 sm:grid-cols-3">
                <div>
                  Original:{" "}
                  <span className="font-mono text-slate-200">{log.original_provider}</span>
                </div>
                <div>
                  Final:{" "}
                  <span className="font-mono text-slate-200">
                    {log.final_provider ?? "none"}
                  </span>
                </div>
                <div>
                  Sequence:{" "}
                  <span className="font-mono text-slate-200">
                    {log.attempted_providers.join(" -> ")}
                  </span>
                </div>
              </div>

              {log.fallback_reason && (
                <p className="text-xs text-amber-300/90">{log.fallback_reason}</p>
              )}

              <div className="space-y-1">
                {log.attempts.map((a) => (
                  <div
                    key={`${log.request_id}-${a.attempt_number}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-950/80 px-3 py-1.5 text-xs"
                  >
                    <span className="font-mono text-slate-300">
                      #{a.attempt_number} {a.provider} — {a.status}
                      {a.failure_category ? ` (${a.failure_category})` : ""}
                    </span>
                    {a.retry_delay_ms > 0 && (
                      <span className="text-slate-400">
                        retry delay: {a.retry_delay_ms} ms
                      </span>
                    )}
                    {a.error_message && (
                      <span className="w-full truncate text-rose-400">
                        {a.error_message}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
