import type {
  BenchmarkResponse,
  ClinicalPreset,
  DiagnoseResponse,
  HistoryResponse,
  SymptomsResponse,
  SymptomValue,
} from "../types/clinical";

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  if (!response.ok) {
    let message = `Ошибка сервера (${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) {
        message = errBody.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

export function fetchSymptoms(): Promise<SymptomsResponse> {
  return fetchJson<SymptomsResponse>("/api/symptoms");
}

export function fetchPresets(): Promise<{ presets: ClinicalPreset[] }> {
  return fetchJson<{ presets: ClinicalPreset[] }>("/api/presets");
}

export function postDiagnose(payload: {
  symptoms: Record<string, SymptomValue>;
  patient_code: string | null;
  mode: string;
}): Promise<DiagnoseResponse> {
  return fetchJson<DiagnoseResponse>("/api/diagnose", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchHistory(): Promise<HistoryResponse> {
  return fetchJson<HistoryResponse>("/api/history");
}

export function fetchBenchmark(): Promise<BenchmarkResponse> {
  return fetchJson<BenchmarkResponse>("/api/benchmark");
}
