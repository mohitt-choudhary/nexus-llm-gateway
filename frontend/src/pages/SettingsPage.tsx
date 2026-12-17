import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Save, Trash2 } from "lucide-react";
import {
  clearGatewayCache,
  fetchRuntimeSettings,
  updateRuntimeSettings,
} from "../services/api";
import type { GatewayRuntimeSettings } from "../types/gateway";

export function SettingsPage() {
  const [settings, setSettings] = useState<GatewayRuntimeSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchRuntimeSettings()
      .then((data) => setSettings(data))
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load settings");
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await updateRuntimeSettings(settings);
      setSettings(updated);
      setMessage("Settings updated.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  const handleClearCache = async () => {
    setError(null);
    setMessage(null);
    try {
      const res = await clearGatewayCache();
      setMessage(`Cleared ${res.deleted_keys} cached response(s).`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to clear cache");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Gateway Settings</h2>
        <p className="mt-1 text-sm text-slate-400">
          Configure Redis response caching and default rate-limit policies.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-800/60 bg-emerald-950/30 p-4 text-sm text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {loading || !settings ? (
        <div className="h-48 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60" />
      ) : (
        <form
          onSubmit={handleSave}
          className="space-y-5 rounded-xl border border-slate-800 bg-slate-900/60 p-6"
        >
          <label className="flex items-center gap-3 text-sm text-slate-200">
            <input
              type="checkbox"
              checked={settings.cache_enabled}
              onChange={(e) =>
                setSettings({ ...settings, cache_enabled: e.target.checked })
              }
              className="accent-indigo-500"
            />
            Enable Redis Response Caching
          </label>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs text-slate-300">
                Default Cache TTL (seconds)
              </label>
              <input
                type="number"
                min={1}
                value={settings.default_cache_ttl_seconds}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    default_cache_ttl_seconds: Number(e.target.value),
                  })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-300">
                Default Rate Limit (RPM)
              </label>
              <input
                type="number"
                min={1}
                value={settings.default_rate_limit_rpm}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    default_rate_limit_rpm: Number(e.target.value),
                  })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-300">
                Default Daily Quota
              </label>
              <input
                type="number"
                min={1}
                value={settings.default_daily_quota}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    default_daily_quota: Number(e.target.value),
                  })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              <Save className="h-4 w-4" />
              {saving ? "Saving..." : "Save Settings"}
            </button>

            <button
              type="button"
              onClick={handleClearCache}
              className="inline-flex items-center gap-2 rounded-lg border border-rose-800/60 bg-rose-950/30 px-4 py-2 text-sm font-medium text-rose-300 hover:bg-rose-900/40"
            >
              <Trash2 className="h-4 w-4" />
              Invalidate Cache
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
