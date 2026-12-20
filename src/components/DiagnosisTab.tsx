import { useMemo, useRef } from 'react';
import type {
  ClinicalPreset,
  DiagnoseResponse,
  SurveyMode,
  SymptomItem,
  SymptomValue,
} from '../types/clinical';
import {
  countAnswerStats,
  getVisibleSymptoms,
} from '../utils/clinicalHelpers';
import { DiagnosisResultsPanel } from './DiagnosisResultsPanel';

interface DiagnosisTabProps {
  domains: string[];
  symptoms: SymptomItem[];
  presets: ClinicalPreset[];
  minimalTestCount: number;
  mode: SurveyMode;
  patientCode: string;
  answers: Record<string, SymptomValue>;
  activePresetId: string | null;
  loadingData: boolean;
  dataError: string | null;
  diagnoseResult: DiagnoseResponse | null;
  diagnosing: boolean;
  diagnoseError: string | null;
  validationMessage: string | null;
  onModeChange: (mode: SurveyMode) => void;
  onPatientCodeChange: (code: string) => void;
  onSelectPreset: (presetId: string) => void;
  onAnswerChange: (symptomId: string, val: SymptomValue) => void;
  onFillRemainingNo: () => void;
  onResetAll: () => void;
  onRunDiagnosis: () => Promise<void>;
}

export function DiagnosisTab({
  domains,
  symptoms,
  presets,
  minimalTestCount,
  mode,
  patientCode,
  answers,
  activePresetId,
  loadingData,
  dataError,
  diagnoseResult,
  diagnosing,
  diagnoseError,
  validationMessage,
  onModeChange,
  onPatientCodeChange,
  onSelectPreset,
  onAnswerChange,
  onFillRemainingNo,
  onResetAll,
  onRunDiagnosis,
}: DiagnosisTabProps) {
  const resultsRef = useRef<HTMLDivElement | null>(null);

  const visibleSymptoms = useMemo(
    () => getVisibleSymptoms(symptoms, mode),
    [symptoms, mode]
  );

  const stats = useMemo(
    () => countAnswerStats(symptoms, visibleSymptoms, answers),
    [symptoms, visibleSymptoms, answers]
  );

  const handleSubmit = async () => {
    await onRunDiagnosis();
    if (resultsRef.current) {
      resultsRef.current.scrollTop = 0;
      if (window.innerWidth < 1024) {
        resultsRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  };

  return (
    <section id="panel-diagnosis" role="tabpanel" aria-labelledby="tab-btn-diagnosis">
      {/* Верхняя панель параметров опроса и пресетов */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 mb-5">
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-end">
          <div className="xl:col-span-5">
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 mb-1">
              Дифференциальная диагностика неврозов
            </h1>
            <p className="text-xs sm:text-sm text-slate-600">
              Клиническая база знаний А.М. Свядоща и А.В. Снежневского · Продукционная ЭС (experta) · ZETBraid · Тесты Закревского–Журавлева
            </p>
          </div>

          <div className="xl:col-span-4">
            <span className="block text-xs font-semibold text-slate-600 mb-1.5">
              Режим опроса
            </span>
            <div
              role="group"
              aria-label="Выбор режима опроса"
              className="grid grid-cols-1 sm:grid-cols-2 gap-1 p-1 bg-slate-100 border border-slate-200 rounded-lg"
            >
              <button
                type="button"
                id="mode-full-btn"
                onClick={() => onModeChange('full')}
                className={`px-3 py-1.5 text-xs rounded-md whitespace-nowrap transition-colors cursor-pointer ${
                  mode === 'full'
                    ? 'bg-white text-slate-900 font-semibold shadow-xs'
                    : 'text-slate-600 hover:text-slate-900 font-medium'
                }`}
              >
                Полный опрос ({symptoms.length || 34})
              </button>
              <button
                type="button"
                id="mode-express-btn"
                onClick={() => onModeChange('express')}
                className={`px-3 py-1.5 text-xs rounded-md whitespace-nowrap transition-colors cursor-pointer ${
                  mode === 'express'
                    ? 'bg-white text-slate-900 font-semibold shadow-xs'
                    : 'text-slate-600 hover:text-slate-900 font-medium'
                }`}
              >
                Экспресс-опрос ({minimalTestCount})
              </button>
            </div>
          </div>

          <div className="xl:col-span-3">
            <label
              htmlFor="patient-code-input"
              className="block text-xs font-semibold text-slate-600 mb-1.5"
            >
              Код карты пациента
            </label>
            <input
              type="text"
              id="patient-code-input"
              value={patientCode}
              onChange={(e) => onPatientCodeChange(e.target.value)}
              placeholder="ПАЦ-2026-001"
              maxLength={64}
              className="w-full px-3 py-1.5 text-sm font-mono-tabular text-slate-900 bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-blue-700 focus:ring-2 focus:ring-blue-700/15"
            />
          </div>
        </div>

        <hr className="border-slate-200 my-4" />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-slate-600 mr-1">
              Клинические пресеты:
            </span>
            {presets.map((preset) => {
              const isSelected = activePresetId === preset.id;
              return (
                <button
                  key={preset.id}
                  type="button"
                  title={preset.description}
                  onClick={() => onSelectPreset(preset.id)}
                  className={`px-3 py-1.5 text-xs font-medium rounded-lg border whitespace-nowrap transition-colors cursor-pointer ${
                    isSelected
                      ? 'bg-blue-700 border-blue-700 text-white'
                      : 'bg-slate-100 border-slate-200 text-slate-900 hover:bg-blue-50 hover:border-blue-200 hover:text-blue-700'
                  }`}
                >
                  {preset.name}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              id="btn-fill-remaining-no"
              onClick={onFillRemainingNo}
              className="text-xs font-medium text-blue-700 hover:underline whitespace-nowrap cursor-pointer"
            >
              Отметить незаполненные как «Нет (0)»
            </button>
            <button
              type="button"
              id="btn-reset-all"
              onClick={onResetAll}
              className="text-xs font-medium text-blue-700 hover:underline whitespace-nowrap cursor-pointer"
            >
              Сбросить все в «Пропущено»
            </button>
          </div>
        </div>
      </div>

      {/* Двухколоночная рабочая сетка: анкета слева, липкое заключение справа */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <div className="flex flex-wrap items-baseline justify-between gap-2 mb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  {mode === 'express'
                    ? `Экспресс-опрос (минимальный тест А.Д. Закревского · ${minimalTestCount} вопросов)`
                    : `Клинические признаки (полный профиль · ${symptoms.length})`}
                </h2>
                <p className="text-xs text-slate-600 mt-0.5">
                  {mode === 'express'
                    ? 'Отобраны наиболее информативные признаки по весам Ю.И. Журавлева. Остальные признаки доопределяются алгоритмом ZETBraid.'
                    : 'Для каждого симптома выберите значение: Да (1), Нет (0) или Пропущено (null).'}
                </p>
              </div>
              <div className="font-mono-tabular text-xs text-slate-600">
                В анкете: {stats.filledVisible} / {stats.totalVisible} · Всего
                пропусков: {stats.missingTotal}
              </div>
            </div>

            {loadingData && (
              <div className="py-12 text-center text-sm text-slate-500">
                Загрузка клинического справочника...
              </div>
            )}

            {!loadingData && dataError && (
              <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm">
                Не удалось загрузить справочник симптомов: {dataError}
              </div>
            )}

            {!loadingData && !dataError && mode === 'express' && (
              <div>
                <div className="flex items-baseline justify-between pb-2 mb-2 border-b border-slate-200">
                  <h3 className="text-sm font-bold text-slate-900">
                    Ключевые вопросы минимального теста А.Д. Закревского
                  </h3>
                  <span className="font-mono-tabular text-xs text-slate-500">
                    {visibleSymptoms.length} признаков
                  </span>
                </div>
                <div className="divide-y divide-slate-100">
                  {visibleSymptoms.map((s) => (
                    <SymptomRow
                      key={s.id}
                      symptom={s}
                      value={answers[s.id] ?? null}
                      onChange={onAnswerChange}
                    />
                  ))}
                </div>
              </div>
            )}

            {!loadingData && !dataError && mode === 'full' && (
              <div className="space-y-6">
                {domains.map((domain) => {
                  const domainItems = visibleSymptoms.filter(
                    (s) => s.domain === domain
                  );
                  if (domainItems.length === 0) return null;
                  return (
                    <div key={domain}>
                      <div className="flex items-baseline justify-between pb-2 mb-2 border-b border-slate-200">
                        <h3 className="text-sm font-bold text-slate-900">
                          {domain}
                        </h3>
                        <span className="font-mono-tabular text-xs text-slate-500">
                          {domainItems.length}
                        </span>
                      </div>
                      <div className="divide-y divide-slate-100">
                        {domainItems.map((s) => (
                          <SymptomRow
                            key={s.id}
                            symptom={s}
                            value={answers[s.id] ?? null}
                            onChange={onAnswerChange}
                          />
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            <div className="mt-5 pt-4 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs text-slate-600">
                При наличии пропусков автоматически применяется алгоритм ZETBraid.
              </span>
              <button
                type="button"
                id="btn-run-diagnosis"
                disabled={diagnosing || loadingData}
                onClick={handleSubmit}
                className="px-5 py-2.5 text-sm font-semibold text-white bg-blue-700 rounded-lg hover:bg-blue-800 disabled:opacity-60 transition-colors whitespace-nowrap cursor-pointer"
              >
                {diagnosing ? 'Выполняется анализ...' : 'Провести диагностику'}
              </button>
            </div>
          </div>
        </div>

        <div className="lg:col-span-5">
          <DiagnosisResultsPanel
            ref={resultsRef}
            result={diagnoseResult}
            loading={diagnosing}
            error={diagnoseError}
            validationMessage={validationMessage}
          />
        </div>
      </div>
    </section>
  );
}

interface SymptomRowProps {
  symptom: SymptomItem;
  value: SymptomValue;
  onChange: (symptomId: string, val: SymptomValue) => void;
}

function SymptomRow({ symptom, value, onChange }: SymptomRowProps) {
  const radioName = `sym_${symptom.id}`;

  return (
    <div
      data-symptom-id={symptom.id}
      className="py-3 px-2 hover:bg-slate-50 rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors"
    >
      <div className="min-w-0 flex-1">
        <div className="text-sm font-semibold text-slate-900">
          {symptom.name}
        </div>
        <div className="font-mono-tabular text-[11px] text-slate-500 mt-0.5">
          <span>{symptom.domain}</span>
          <span aria-hidden="true"> · </span>
          <span>Вес Журавлева: {Number(symptom.zhuravlev_weight).toFixed(2)}</span>
          <span aria-hidden="true"> · </span>
          {symptom.in_minimal_test ? (
            <span className="text-blue-700 font-semibold">
              Мин. тест №{symptom.minimal_test_rank}
            </span>
          ) : (
            <span>Доп. признак</span>
          )}
        </div>
        <div className="text-xs text-slate-600 mt-1">{symptom.question}</div>
      </div>

      <div
        role="radiogroup"
        aria-label={symptom.name}
        className="inline-flex items-center self-start sm:self-center p-0.5 bg-slate-100 border border-slate-200 rounded-lg shrink-0"
      >
        <label className="cursor-pointer">
          <input
            type="radio"
            name={radioName}
            checked={value === 1}
            onChange={() => onChange(symptom.id, 1)}
            className="sr-only"
          />
          <span
            className={`block px-2.5 py-1 text-xs rounded-md whitespace-nowrap transition-colors ${
              value === 1
                ? 'bg-blue-700 text-white font-semibold'
                : 'text-slate-600 hover:text-slate-900 font-medium'
            }`}
          >
            Да (1)
          </span>
        </label>

        <label className="cursor-pointer">
          <input
            type="radio"
            name={radioName}
            checked={value === 0}
            onChange={() => onChange(symptom.id, 0)}
            className="sr-only"
          />
          <span
            className={`block px-2.5 py-1 text-xs rounded-md whitespace-nowrap transition-colors ${
              value === 0
                ? 'bg-white text-slate-900 font-semibold shadow-xs'
                : 'text-slate-600 hover:text-slate-900 font-medium'
            }`}
          >
            Нет (0)
          </span>
        </label>

        <label className="cursor-pointer">
          <input
            type="radio"
            name={radioName}
            checked={value === null || value === undefined}
            onChange={() => onChange(symptom.id, null)}
            className="sr-only"
          />
          <span
            className={`block px-2.5 py-1 text-xs rounded-md whitespace-nowrap transition-colors ${
              value === null || value === undefined
                ? 'bg-slate-200 text-slate-800 font-semibold'
                : 'text-slate-600 hover:text-slate-900 font-medium'
            }`}
          >
            Пропущено
          </span>
        </label>
      </div>
    </div>
  );
}
