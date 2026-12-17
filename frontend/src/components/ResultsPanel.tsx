import { useMemo, useState } from "react";
import type { AssessResult } from "../api/client";

function esiStyles(level: number): string {
  // color badge by esi 1-5
  switch (level) {
    case 1:
      return "bg-rose-600 text-white ring-rose-400/50";
    case 2:
      return "bg-orange-500 text-slate-950 ring-orange-300/50";
    case 3:
      return "bg-amber-400 text-slate-950 ring-amber-200/50";
    case 4:
      return "bg-emerald-500 text-slate-950 ring-emerald-300/50";
    default:
      return "bg-sky-500 text-slate-950 ring-sky-300/50";
  }
}

export function ResultsPanel({ data }: { data: AssessResult }) {
  // api returns loose json; cast so we can dot into it
  const rec = data.recommendation as Record<string, unknown>;
  const profile = data.patient_profile as Record<string, unknown>;
  const evidence = data.evidence_packet as Record<string, unknown>;
  const meta = data.orchestration_meta as Record<string, unknown>;

  const esi = Number(rec.esi_level) || 3;
  const chunks = (evidence.chunks as Record<string, unknown>[]) || [];
  const citations = (rec.inline_citations as string[]) || [];
  const critique = (rec.critique_rounds as string[]) || [];
  const workup = (rec.suggested_workup as string[]) || [];

  const [openIdx, setOpenIdx] = useState<number | null>(null); // which citation is expanded

  const lowConf = Boolean(evidence.low_confidence);

  const pipelineErrors = meta.pipeline_errors as string[] | undefined;

  const overrideNote = useMemo(() => {
    // stringify severity tool triggers for the banner
    const sev = rec.severity_override as Record<string, unknown> | undefined;
    if (!sev?.should_escalate) return null;
    return (sev.triggers as string[])?.join(", ") || "escalation flag";
  }, [rec]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">ESI suggestion</p>
          <div className="mt-2 flex items-center gap-3">
            <span
              className={`inline-flex h-14 min-w-[3.5rem] items-center justify-center rounded-xl text-2xl font-bold ring-2 ${esiStyles(esi)}`}
            >
              {esi}
            </span>
            <div>
              <p className="font-display text-lg font-semibold text-white">Triage recommendation</p>
              <p className="text-sm text-slate-400">{String(rec.disposition || "")}</p>
            </div>
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-950/80 px-4 py-3 text-right">
          <p className="text-xs text-slate-500">Urgency score (Agent 1)</p>
          <p className="font-display text-2xl font-semibold text-teal-400">
            {Number(profile.urgency_score ?? 0).toFixed(0)}
          </p>
        </div>
      </div>

      {overrideNote && (
        <div className="rounded-xl border border-amber-700/50 bg-amber-950/40 px-4 py-3 text-sm text-amber-100">
          <span className="font-semibold">Severity override tool: </span>
          consider escalation — {overrideNote}
        </div>
      )}

      {lowConf && (
        <div className="rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-slate-300">
          Evidence retrieval marked <span className="font-medium text-amber-300">low confidence</span> — verify
          against local protocols.
        </div>
      )}

      {pipelineErrors && pipelineErrors.length > 0 && (
        <div className="rounded-xl border border-rose-900/60 bg-rose-950/30 px-4 py-3 text-sm text-rose-200">
          <p className="font-semibold">Orchestrator notes</p>
          <ul className="mt-1 list-inside list-disc text-rose-100/90">
            {pipelineErrors.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
        </div>
      )}

      <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6">
        <h3 className="font-display text-base font-semibold text-white">Suggested workup</h3>
        <ul className="mt-3 list-inside list-disc space-y-1 text-sm text-slate-300">
          {workup.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6">
        <h3 className="font-display text-base font-semibold text-white">Rationale</h3>
        <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-slate-300">
          {String(rec.rationale || "")}
        </p>
      </section>

      {critique.length > 0 && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6">
          <h3 className="font-display text-base font-semibold text-white">Adversarial critique (Agent 3)</h3>
          <ul className="mt-3 space-y-2 text-sm text-slate-400">
            {critique.map((c, i) => (
              <li key={i} className="rounded-lg border border-slate-800 bg-slate-950/50 px-3 py-2">
                {c}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6">
        <h3 className="font-display text-base font-semibold text-white">Citations & evidence</h3>
        <ul className="mt-3 space-y-2">
          {citations.map((c, i) => (
            <li key={i}>
              <button
                type="button"
                className="text-left text-sm text-teal-400 underline decoration-teal-500/40 underline-offset-2 hover:text-teal-300"
                onClick={() => setOpenIdx(openIdx === i ? null : i)}
              >
                {c}
              </button>
              {openIdx === i && chunks[i] && (
                <p className="mt-2 rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs leading-relaxed text-slate-400">
                  {String(chunks[i].content || "")}
                </p>
              )}
            </li>
          ))}
        </ul>
        {chunks.length === 0 && (
          <p className="mt-2 text-sm text-slate-500">No retrieved chunks (degraded retrieval path).</p>
        )}
      </section>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-6">
        <h3 className="font-display text-base font-semibold text-white">Differential (Agent 1)</h3>
        <ul className="mt-3 flex flex-wrap gap-2">
          {((profile.differential_diagnoses as string[]) || []).map((d) => (
            <li
              key={d}
              className="rounded-full border border-slate-700 bg-slate-950 px-3 py-1 text-xs text-slate-300"
            >
              {d}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
