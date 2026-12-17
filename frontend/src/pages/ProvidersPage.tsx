import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Cpu, Send, XCircle } from "lucide-react";
import { fetchProviders, sendChatCompletion } from "../services/api";
import type {
  ChatCompletionResponse,
  ChatMessage,
  ProviderName,
  ProviderStatusInfo,
} from "../types/gateway";

export function ProvidersPage() {
  const [providers, setProviders] = useState<ProviderStatusInfo[]>([]);
  const [loadingProviders, setLoadingProviders] = useState(true);
  const [providersError, setProvidersError] = useState<string | null>(null);

  const [selectedProvider, setSelectedProvider] = useState<ProviderName>("gemini");
  const [model, setModel] = useState("");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [userPrompt, setUserPrompt] = useState("");
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState("512");

  const [submitting, setSubmitting] = useState(false);
  const [response, setResponse] = useState<ChatCompletionResponse | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchProviders()
      .then((data) => {
        if (active) {
          setProviders(data);
          setProvidersError(null);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setProvidersError(
            err instanceof Error ? err.message : "Failed to load providers"
          );
        }
      })
      .finally(() => {
        if (active) setLoadingProviders(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const activeProviderInfo = providers.find((p) => p.name === selectedProvider);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userPrompt.trim()) return;

    setSubmitting(true);
    setChatError(null);
    setResponse(null);

    const messages: ChatMessage[] = [];
    if (systemPrompt.trim()) {
      messages.push({ role: "system", content: systemPrompt.trim() });
    }
    messages.push({ role: "user", content: userPrompt.trim() });

    const parsedMaxTokens = maxTokens.trim() ? Number(maxTokens) : undefined;

    try {
      const res = await sendChatCompletion({
        provider: selectedProvider,
        model: model.trim() || undefined,
        messages,
        temperature,
        max_tokens: parsedMaxTokens,
      });
      setResponse(res);
    } catch (err: unknown) {
      setChatError(
        err instanceof Error ? err.message : "Chat completion request failed"
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">LLM Providers</h2>
        <p className="mt-1 text-sm text-slate-400">
          Live provider configuration status and unified chat completion playground.
        </p>
      </div>

      {/* Provider Status Cards */}
      {providersError ? (
        <div className="flex items-center gap-2 rounded-xl border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{providersError}</span>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-3">
          {loadingProviders
            ? Array.from({ length: 3 }).map((_, idx) => (
                <div
                  key={idx}
                  className="h-28 animate-pulse rounded-xl border border-slate-800 bg-slate-900/60"
                />
              ))
            : providers.map((p) => (
                <button
                  key={p.name}
                  type="button"
                  onClick={() => setSelectedProvider(p.name)}
                  className={`rounded-xl border p-5 text-left transition-colors ${
                    selectedProvider === p.name
                      ? "border-indigo-500 bg-indigo-950/20"
                      : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <Cpu className="h-4 w-4 text-indigo-400" />
                      <span className="font-semibold text-slate-100">
                        {p.display_name}
                      </span>
                    </div>
                    {p.configured ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-400">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Configured
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-400">
                        <XCircle className="h-3.5 w-3.5" />
                        Not Configured
                      </span>
                    )}
                  </div>
                  <p className="mt-3 text-xs text-slate-400">
                    Default model:{" "}
                    <span className="font-mono text-slate-300">{p.default_model}</span>
                  </p>
                </button>
              ))}
        </div>
      )}

      {/* Playground */}
      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleSubmit}
          className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6"
        >
          <h3 className="text-base font-semibold text-white">Playground</h3>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                Provider
              </label>
              <select
                value={selectedProvider}
                onChange={(e) => setSelectedProvider(e.target.value as ProviderName)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
              >
                <option value="gemini">Google Gemini</option>
                <option value="openai">OpenAI</option>
                <option value="groq">Groq</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                Model (optional)
              </label>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                placeholder={activeProviderInfo?.default_model ?? "Default model"}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                Temperature ({temperature})
              </label>
              <input
                type="range"
                min="0"
                max="2"
                step="0.1"
                value={temperature}
                onChange={(e) => setTemperature(Number(e.target.value))}
                className="w-full accent-indigo-500"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">
                Max Output Tokens
              </label>
              <input
                type="number"
                min="1"
                max="32768"
                value={maxTokens}
                onChange={(e) => setMaxTokens(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">
              System Prompt (optional)
            </label>
            <textarea
              rows={2}
              value={systemPrompt}
              onChange={(e) => setSystemPrompt(e.target.value)}
              placeholder="You are a helpful AI assistant."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">
              User Prompt
            </label>
            <textarea
              rows={4}
              required
              value={userPrompt}
              onChange={(e) => setUserPrompt(e.target.value)}
              placeholder="Enter a test prompt..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || !userPrompt.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {submitting ? "Sending..." : "Send Prompt"}
          </button>
        </form>

        {/* Normalized Response */}
        <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6">
          <h3 className="text-base font-semibold text-white">Response</h3>

          {chatError && (
            <div className="flex items-start gap-2 rounded-lg border border-rose-800/60 bg-rose-950/30 p-4 text-sm text-rose-300">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{chatError}</span>
            </div>
          )}

          {response ? (
            <div className="space-y-4">
              <div className="rounded-lg border border-slate-800 bg-slate-950 p-4 text-sm whitespace-pre-wrap text-slate-200">
                {response.content}
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs text-slate-400">
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <span className="block text-slate-500">Provider / Model</span>
                  <span className="font-mono text-slate-200">
                    {response.provider} / {response.model}
                  </span>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <span className="block text-slate-500">Tokens (in / out / total)</span>
                  <span className="font-mono text-slate-200">
                    {response.usage.prompt_tokens} / {response.usage.completion_tokens} /{" "}
                    {response.usage.total_tokens}
                  </span>
                </div>
                <div className="col-span-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <span className="block text-slate-500">Request ID</span>
                  <span className="font-mono text-slate-300">{response.request_id}</span>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <span className="block text-slate-500">Attempts / Latency</span>
                  <span className="font-mono text-slate-200">
                    {response.attempt_count ?? 1} attempt(s) / {response.total_latency_ms ?? 0} ms
                  </span>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <span className="block text-slate-500">Fallback</span>
                  <span className="font-mono text-slate-200">
                    {response.fallback_occurred
                      ? `Yes (from ${response.selected_provider})`
                      : "No"}
                  </span>
                </div>
              </div>
            </div>
          ) : (
            !chatError && (
              <p className="text-sm text-slate-500">
                Send a prompt to inspect the normalized gateway response.
              </p>
            )
          )}
        </div>
      </div>
    </div>
  );
}
