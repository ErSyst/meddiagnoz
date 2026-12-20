import type {
  ConsultationHistoryItem,
  SurveyMode,
  SymptomItem,
  SymptomValue,
} from '../types/clinical';

export function getVisibleSymptoms(
  symptoms: SymptomItem[],
  mode: SurveyMode
): SymptomItem[] {
  if (mode === 'express') {
    return symptoms
      .filter((s) => s.in_minimal_test)
      .sort((a, b) => (a.minimal_test_rank ?? 999) - (b.minimal_test_rank ?? 999));
  }
  return symptoms;
}

export function countAnswerStats(
  allSymptoms: SymptomItem[],
  visibleSymptoms: SymptomItem[],
  answers: Record<string, SymptomValue>
): {
  filledVisible: number;
  totalVisible: number;
  missingTotal: number;
  hasAnyAnswer: boolean;
} {
  let filledVisible = 0;
  for (const s of visibleSymptoms) {
    const val = answers[s.id];
    if (val === 0 || val === 1) {
      filledVisible += 1;
    }
  }

  let missingTotal = 0;
  let hasAnyAnswer = false;
  for (const s of allSymptoms) {
    const val = answers[s.id];
    if (val === 0 || val === 1) {
      hasAnyAnswer = true;
    } else {
      missingTotal += 1;
    }
  }

  return {
    filledVisible,
    totalVisible: visibleSymptoms.length,
    missingTotal,
    hasAnyAnswer,
  };
}

export function buildEmptyAnswers(
  symptoms: SymptomItem[]
): Record<string, SymptomValue> {
  const result: Record<string, SymptomValue> = {};
  for (const s of symptoms) {
    result[s.id] = null;
  }
  return result;
}

export function fillMissingAnswersAsZero(
  visibleSymptoms: SymptomItem[],
  answers: Record<string, SymptomValue>
): Record<string, SymptomValue> {
  const next = { ...answers };
  for (const s of visibleSymptoms) {
    if (next[s.id] === null || next[s.id] === undefined) {
      next[s.id] = 0;
    }
  }
  return next;
}

export function filterConsultations(
  items: ConsultationHistoryItem[],
  query: string
): ConsultationHistoryItem[] {
  const normalized = query.trim().toLowerCase();
  if (!normalized) return items;
  return items.filter(
    (item) =>
      item.patient_code.toLowerCase().includes(normalized) ||
      item.es_diagnosis.toLowerCase().includes(normalized) ||
      item.nb_diagnosis.toLowerCase().includes(normalized) ||
      item.svm_diagnosis.toLowerCase().includes(normalized)
  );
}

export function formatRussianDateTime(isoStr: string): string {
  if (!isoStr) return '—';
  const parsed = new Date(isoStr);
  if (Number.isNaN(parsed.getTime())) return isoStr;
  return parsed.toLocaleString('ru-RU', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function generateDefaultPatientCode(now: Date = new Date()): string {
  const hh = String(now.getHours()).padStart(2, '0');
  const mm = String(now.getMinutes()).padStart(2, '0');
  const ss = String(now.getSeconds()).padStart(2, '0');
  return `ПАЦ-${hh}${mm}${ss}`;
}
