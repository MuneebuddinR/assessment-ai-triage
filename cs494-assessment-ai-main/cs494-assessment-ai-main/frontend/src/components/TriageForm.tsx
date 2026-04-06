import { useAppStore } from "../store";
import type { VitalsPayload } from "../api/client";

function num(v: string): number | undefined {
  const n = Number(v);
  // blank input -> undefined so we dont send NaN
  return v === "" || Number.isNaN(n) ? undefined : n;
}

export function TriageForm({
  onSubmit,
  disabled,
}: {
  onSubmit: () => void;
  disabled: boolean;
}) {
  const form = useAppStore((s) => s.form);
  const setField = useAppStore((s) => s.setField);
  const setMedicationsText = useAppStore((s) => s.setMedicationsText);

  const setVitals = (patch: Partial<VitalsPayload>) => {
    // patch one vital at a time into form.vitals
    setField("vitals", { ...form.vitals, ...patch });
  };

  return (
    <div className="space-y-6 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur">
      <div>
        <h2 className="font-display text-lg font-semibold text-white">Patient intake</h2>
        <p className="mt-1 text-sm text-slate-400">
          Enter chief complaint, vitals, and context. This demo supports triage-style prioritization only.
        </p>
      </div>

      <label className="block">
        <span className="text-sm font-medium text-slate-300">Chief complaint</span>
        <textarea
          className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-teal-500 focus:outline-none focus:ring-1 focus:ring-teal-500"
          rows={3}
          placeholder="e.g. Chest pressure radiating to the jaw for 20 minutes"
          value={form.chief_complaint}
          onChange={(e) => setField("chief_complaint", e.target.value)}
          disabled={disabled}
        />
      </label>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {/* vitals numeric fields */}
        {(
          [
            ["heart_rate", "Heart rate (bpm)"],
            ["sbp", "Systolic BP"],
            ["dbp", "Diastolic BP"],
            ["spo2", "SpO₂ (%)"],
            ["temp_c", "Temp (°C)"],
            ["rr", "Resp. rate"],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="block">
            <span className="text-sm font-medium text-slate-300">{label}</span>
            <input
              type="number"
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-teal-500 focus:outline-none focus:ring-1 focus:ring-teal-500"
              value={form.vitals[key] ?? ""}
              onChange={(e) => setVitals({ [key]: num(e.target.value) ?? null })}
              disabled={disabled}
            />
          </label>
        ))}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block">
          <span className="text-sm font-medium text-slate-300">Age</span>
          <input
            type="number"
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            value={form.demographics.age ?? ""}
            onChange={(e) =>
              setField("demographics", {
                ...form.demographics,
                age: num(e.target.value) ?? null,
              })
            }
            disabled={disabled}
          />
        </label>
        <label className="block">
          <span className="text-sm font-medium text-slate-300">Sex</span>
          <input
            type="text"
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            placeholder="M / F / other"
            value={form.demographics.sex ?? ""}
            onChange={(e) =>
              setField("demographics", { ...form.demographics, sex: e.target.value || null })
            }
            disabled={disabled}
          />
        </label>
      </div>

      <label className="block">
        <span className="text-sm font-medium text-slate-300">Past medical history</span>
        <textarea
          className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
          rows={2}
          value={form.history}
          onChange={(e) => setField("history", e.target.value)}
          disabled={disabled}
        />
      </label>

      <label className="block">
        <span className="text-sm font-medium text-slate-300">Medications (comma-separated)</span>
        <input
          type="text"
          className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
          placeholder="aspirin, metformin, ..."
          value={form.medications.join(", ")}
          onChange={(e) => setMedicationsText(e.target.value)}
          disabled={disabled}
        />
      </label>

      <button
        type="button"
        onClick={onSubmit}
        disabled={disabled || !form.chief_complaint.trim()}
        className="w-full rounded-xl bg-teal-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-teal-400 disabled:cursor-not-allowed disabled:opacity-40"
      >
        Run multi-agent assessment
      </button>
    </div>
  );
}
