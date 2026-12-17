import { useEffect, useState } from "react";
import { AlertCircle, Check, Copy, KeyRound, Plus, Trash2 } from "lucide-react";
import { createApiKey, fetchApiKeys, revokeApiKey } from "../services/api";
import type { APIKeyInfo } from "../types/gateway";

export function ApiKeysPage() {
  const [keys, setKeys] = useState<APIKeyInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [rpm, setRpm] = useState(60);
  const [dailyQuota, setDailyQuota] = useState(1000);
  const [creating, setCreating] = useState(false);

  const [newRawKey, setNewRawKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [confirmRevokeId, setConfirmRevokeId] = useState<string | null>(null);

  const loadKeys = () => {
    setLoading(true);
    fetchApiKeys()
      .then((data) => {
        setKeys(data);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load API keys");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadKeys();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    setError(null);
    setNewRawKey(null);
    try {
      const created = await createApiKey({
        name: name.trim(),
        description: description.trim() || undefined,
        rate_limit_rpm: rpm,
        daily_quota: dailyQuota,
      });
      setNewRawKey(created.raw_key);
      setName("");
      setDescription("");
      loadKeys();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create API key");
    } finally {
      setCreating(false);
    }
  };

  const handleCopy = async () => {
    if (!newRawKey) return;
    await navigator.clipboard.writeText(newRawKey);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleRevoke = async (id: string) => {
    try {
      await revokeApiKey(id);
      setConfirmRevokeId(null);
      loadKeys();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to revoke API key");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">API Keys</h2>
        <p className="mt-1 text-sm text-slate-400">
          Create, manage, and revoke hashed gateway API keys with per-key rate limits.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {newRawKey && (
        <div className="space-y-2 rounded-xl border border-emerald-700/60 bg-emerald-950/30 p-4">
          <p className="text-xs font-semibold text-emerald-300">
            API Key Created — Copy this key now. It will not be shown again.
          </p>
          <div className="flex items-center gap-2">
            <code className="flex-1 rounded bg-slate-950 px-3 py-2 font-mono text-xs text-emerald-200">
              {newRawKey}
            </code>
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-medium text-white hover:bg-emerald-500"
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>
      )}

      <form
        onSubmit={handleCreate}
        className="grid gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6 sm:grid-cols-2 lg:grid-cols-4"
      >
        <div>
          <label className="mb-1 block text-xs text-slate-300">Key Name</label>
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="production-app"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-300">Description</label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional description"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-300">Rate Limit (RPM)</label>
          <input
            type="number"
            min={1}
            value={rpm}
            onChange={(e) => setRpm(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-slate-300">Daily Quota</label>
          <input
            type="number"
            min={1}
            value={dailyQuota}
            onChange={(e) => setDailyQuota(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div className="sm:col-span-2 lg:col-span-4">
          <button
            type="submit"
            disabled={creating || !name.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" />
            {creating ? "Creating..." : "Create API Key"}
          </button>
        </div>
      </form>

      {loading ? (
        <div className="h-40 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60" />
      ) : keys.length === 0 ? (
        <div className="flex items-center gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-400">
          <KeyRound className="h-5 w-5 text-slate-500" />
          <span>No API keys created yet.</span>
        </div>
      ) : (
        <div className="space-y-3">
          {keys.map((k) => (
            <div
              key={k.id}
              className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-4"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2.5">
                  <span className="font-semibold text-white">{k.name}</span>
                  <code className="rounded bg-slate-950 px-2 py-0.5 font-mono text-xs text-slate-400">
                    {k.key_prefix}...
                  </code>
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                      k.is_active && !k.revoked_at
                        ? "bg-emerald-500/10 text-emerald-400"
                        : "bg-rose-500/10 text-rose-400"
                    }`}
                  >
                    {k.is_active && !k.revoked_at ? "Active" : "Revoked"}
                  </span>
                </div>
                <div className="text-xs text-slate-400">
                  Limit: {k.rate_limit_rpm} RPM · Quota: {k.daily_quota}/day
                  {k.expires_at ? ` · Expires: ${k.expires_at}` : ""}
                </div>
              </div>

              {k.is_active && !k.revoked_at && (
                <div>
                  {confirmRevokeId === k.id ? (
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleRevoke(k.id)}
                        className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-500"
                      >
                        Confirm Revoke
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmRevokeId(null)}
                        className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setConfirmRevokeId(k.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-rose-800/60 bg-rose-950/30 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-900/40"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Revoke
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
