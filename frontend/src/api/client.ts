import axios from "axios";

export type VitalsPayload = {
  heart_rate?: number | null;
  sbp?: number | null;
  dbp?: number | null;
  spo2?: number | null;
  temp_c?: number | null;
  rr?: number | null;
};

export type IntakePayload = {
  chief_complaint: string;
  vitals: VitalsPayload;
  history: string;
  medications: string[];
  demographics: { age?: number | null; sex?: string | null };
};

export type AssessResult = {
  patient_profile: Record<string, unknown>;
  evidence_packet: Record<string, unknown>;
  recommendation: Record<string, unknown>;
  orchestration_meta: Record<string, unknown>;
};

// vite proxies /api; long timeout bc agents + llm are slow
const http = axios.create({
  baseURL: "",
  headers: { "Content-Type": "application/json" },
  timeout: 120000,
});

export async function postAssess(body: IntakePayload): Promise<AssessResult> {
  const { data } = await http.post<AssessResult>("/api/assess", body);
  return data;
}
