import { create } from "zustand";
import type { AssessResult, IntakePayload } from "./api/client";

type Status = "idle" | "loading" | "error" | "done";

type State = {
  form: IntakePayload;
  result: AssessResult | null;
  status: Status;
  error: string | null;
  setField: <K extends keyof IntakePayload>(key: K, value: IntakePayload[K]) => void;
  setMedicationsText: (text: string) => void;
  setResult: (r: AssessResult | null) => void;
  setStatus: (s: Status) => void;
  setError: (e: string | null) => void;
};

const defaultForm: IntakePayload = {
  chief_complaint: "",
  vitals: {},
  history: "",
  medications: [],
  demographics: { age: null, sex: "" },
};

// meds string -> array (split on comma/semicolon/newline)
function parseMeds(text: string): string[] {
  return text
    .split(/[,;\n]+/)
    .map((m) => m.trim())
    .filter(Boolean);
}

export const useAppStore = create<State>((set) => ({
  form: defaultForm,
  result: null,
  status: "idle",
  error: null,
  setField: (key, value) =>
    set((s) => ({
      form: { ...s.form, [key]: value },
    })),
  setMedicationsText: (text) =>
    set((s) => ({
      form: {
        ...s.form,
        medications: parseMeds(text),
      },
    })),
  setResult: (r) => set({ result: r }),
  setStatus: (status) => set({ status }),
  setError: (error) => set({ error }),
}));
