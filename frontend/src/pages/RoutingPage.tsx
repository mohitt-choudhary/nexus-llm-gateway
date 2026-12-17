import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, GitBranch, Save, Search } from "lucide-react";
import {
  fetchRoutingConfig,
  fetchRoutingDecision,
  updateRoutingConfig,
} from "../services/api";
import type {
  ProviderName,
  RoutingConfig,
  RoutingDecision,
  RoutingStrategy,
} from "../types/gateway";

const STRATEGIES: { value: RoutingStrategy; label: string }[] = [
  { value: "priority", label: "Priority-based" },
  { value: "lowest_cost", label: "Lowest Configured Cost" },
  { value: "lowest_latency", label: "Lowest Observed Latency" },
  { value: "capability", label: "Capability-based" },
  { value: "explicit", label: "Explicit / Default Provider" },
];

export function RoutingPage() {
  const [config, setConfig] = useState<RoutingConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  const [lookupId, setLookupId] = useState("");
  const [decision, setDecision] = useState<RoutingDecision | null>(null);
  const [lookupError, setLookupError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchRoutingConfig()
      .then((data) => {
        if (active) setConfig(data);
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load routing config");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!config) return;
    setSaving(true);
    setError(null);
    setSavedMessage(null);
    try {
      const updated = await updateRoutingConfig(config);
      setConfig(updated);
      setSavedMessage("Routing configuration saved.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save routing config");
    } finally {
      setSaving(false);
    }
  };

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lookupId.trim()) return;
    setLookupError(null);
    setDecision(null);
    try {
      const res = await fetchRoutingDecision(lookupId.trim());
      setDecision(res);
    } catch (err: unknown) {
      setLookupError(err instanceof Error ? err.message : "Decision not found");
    }
  };

  const updateProviderField = (
    name: ProviderName,
    field: "enabled" | "priority",
    value: boolean | number
  ) => {
    if (!config) return;
    setConfig({
      ...config,
      providers: {
        ...config.providers,
        [name]: {
          ...config.providers[name],
          [field]: value,
        },
      },
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Routing Configuration</h2>
        <p className="mt-1 text-sm text-slate-400">
          Configure intelligent provider selection, priorities, and inspect routing decisions.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {savedMessage && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-800/60 bg-emerald-950/30 p-4 text-sm text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{savedMessage}</span>
        </div>
      )}

      {loading || !config ? (
        <div className="h-64 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60" />
      ) : (
        <form
          onSubmit={handleSave}
          className="space-y-6 rounded-xl border border-slate-800 bg-slate-900/60 p-6"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                Routing Strategy
              </label>
              <select
                value={config.strategy}
                onChange={(e) =>
                  setConfig({ ...config, strategy: e.target.value as RoutingStrategy })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
              >
                {STRATEGIES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                Default Provider
              </label>
              <select
                value={config.default_provider}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    default_provider: e.target.value as ProviderName,
                  })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
              >
                {(Object.keys(config.providers) as ProviderName[]).map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-200">Provider Rules</h3>
            <div className="grid gap-3 md:grid-cols-3">
              {(Object.keys(config.providers) as ProviderName[]).map((name) => {
                const rule = config.providers[name];
                return (
                  <div
                    key={name}
                    className="space-y-3 rounded-lg border border-slate-800 bg-slate-950/70 p-4"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-semibold text-white">
                        {name}
                      </span>
                      <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                        <input
                          type="checkbox"
                          checked={rule.enabled}
                          onChange={(e) =>
                            updateProviderField(name, "enabled", e.target.checked)
                          }
                          className="accent-indigo-500"
                        />
                        Enabled
                      </label>
                    </div>

                    <div>
                      <label className="mb-1 block text-xs text-slate-400">
                        Priority (lower = higher)
                      </label>
                      <input
                        type="number"
                        min={1}
                        max={1000}
                        value={rule.priority}
                        onChange={(e) =>
                          updateProviderField(name, "priority", Number(e.target.value))
                        }
                        className="w-full rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
                      />
                    </div>

                    <div className="space-y-1 text-xs text-slate-400">
                      <div>Cost: ${rule.cost_per_1k_tokens}/1k tokens</div>
                      <div>Latency: {rule.avg_latency_ms} ms</div>
                      <div className="truncate">
                        Models: {rule.supported_models.join(", ")}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-500 disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Configuration"}
          </button>
        </form>
      )}

      {/* Routing Decision Inspector */}
      <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6">
        <div className="flex items-center gap-2">
          <GitBranch className="h-4 w-4 text-indigo-400" />
          <h3 className="text-base font-semibold text-white">
            Inspect Routing Decision
          </h3>
        </div>

        <form onSubmit={handleLookup} className="flex gap-2">
          <input
            type="text"
            value={lookupId}
            onChange={(e) => setLookupId(e.target.value)}
            placeholder="Enter X-Request-ID..."
            className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-sm font-medium text-slate-100 hover:bg-slate-700"
          >
            <Search className="h-4 w-4" />
            Lookup
          </button>
        </form>

        {lookupError && (
          <p className="text-sm text-rose-400">{lookupError}</p>
        )}

        {decision && (
          <div className="grid gap-3 rounded-lg border border-slate-800 bg-slate-950 p-4 text-xs sm:grid-cols-2">
            <div>
              <span className="text-slate-500">Selected Provider / Model</span>
              <p className="font-mono text-slate-200">
                {decision.selected_provider} / {decision.selected_model}
              </p>
            </div>
            <div>
              <span className="text-slate-500">Strategy</span>
              <p className="font-mono text-slate-200">{decision.strategy}</p>
            </div>
            <div className="sm:col-span-2">
              <span className="text-slate-500">Reason</span>
              <p className="text-slate-300">{decision.reason}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
