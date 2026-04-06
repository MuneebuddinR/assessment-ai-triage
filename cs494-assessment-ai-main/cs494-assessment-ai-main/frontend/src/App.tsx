import axios from "axios";
import { postAssess } from "./api/client";
import { TriageForm } from "./components/TriageForm";
import { ResultsPanel } from "./components/ResultsPanel";
import { useAppStore } from "./store";

export default function App() {
  const form = useAppStore((s) => s.form);
  const status = useAppStore((s) => s.status);
  const result = useAppStore((s) => s.result);
  const error = useAppStore((s) => s.error);
  const setStatus = useAppStore((s) => s.setStatus);
  const setResult = useAppStore((s) => s.setResult);
  const setError = useAppStore((s) => s.setError);

  const run = async () => {
    // fire assess; graph runs on the server
    setError(null);
    setStatus("loading");
    try {
      const data = await postAssess(form);
      setResult(data);
      setStatus("done");
    } catch (e: unknown) {
      let msg = "Request failed";
      // prefer fastapi detail string when present
      if (axios.isAxiosError(e)) {
        const d = e.response?.data;
        msg =
          typeof d === "object" && d && "detail" in d
            ? String((d as { detail: unknown }).detail)
            : e.message;
      } else if (e instanceof Error) {
        msg = e.message;
      }
      setError(msg);
      setStatus("error");
    }
  };

  const busy = status === "loading"; // disable form while waiting

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 via-slate-900 to-slate-950">
      <header className="border-b border-slate-800/80 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-5xl flex-col gap-2 px-4 py-8 sm:px-6">
          <p className="text-xs font-medium uppercase tracking-widest text-teal-400/90">CS 494 · Assessment AI</p>
          <h1 className="font-display text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Multi-agent clinical decision support
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-slate-400">
            LangGraph orchestration with intake assessment, guideline RAG, and adversarial synthesis. Not a medical
            device — for coursework and research prototypes only.
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-10 px-4 py-10 sm:px-6">
        <TriageForm onSubmit={run} disabled={busy} />

        {busy && (
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 px-4 py-6 text-center text-sm text-slate-400">
            Running Agents 1–3 via orchestrator…
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-900/50 bg-rose-950/30 px-4 py-3 text-sm text-rose-200">
            {error}
          </div>
        )}

        {result && status === "done" && <ResultsPanel data={result} />}
      </main>

      <footer className="border-t border-slate-800 py-8 text-center text-xs text-slate-600">
        Yusuf Ghani · Muneebuddin Rizwan · Zuhayr Saeed — Spring 2026
      </footer>
    </div>
  );
}
