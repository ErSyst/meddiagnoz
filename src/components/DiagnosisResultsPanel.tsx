import { forwardRef } from 'react';
import type { DiagnoseResponse } from '../types/clinical';

interface DiagnosisResultsPanelProps {
  result: DiagnoseResponse | null;
  loading: boolean;
  error: string | null;
  validationMessage: string | null;
}

export const DiagnosisResultsPanel = forwardRef<
  HTMLDivElement,
  DiagnosisResultsPanelProps
>(function DiagnosisResultsPanel(
  { result, loading, error, validationMessage },
  ref
) {
  return (
    <div
      ref={ref}
      id="diagnosis-results-container"
      className="bg-white border border-slate-200 rounded-xl p-5 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto"
    >
      {loading && (
        <div className="py-12 text-center text-slate-600">
          <div
            className="inline-block w-5 h-5 border-2 border-blue-700 border-t-transparent rounded-full animate-spin mb-3"
            role="status"
            aria-label="Загрузка"
          />
          <p className="text-sm">
            Запуск ZETBraid, экспертной системы и ML-классификаторов...
          </p>
        </div>
      )}

      {!loading && validationMessage && (
        <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm font-medium">
          {validationMessage}
        </div>
      )}

      {!loading && !validationMessage && error && (
        <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm font-medium">
          Ошибка диагностики: {error}
        </div>
      )}

      {!loading && !validationMessage && !error && !result && (
        <div className="py-10 text-center">
          <h2 className="text-lg font-bold text-slate-900 mb-2">
            Ожидание клинических данных
          </h2>
          <p className="text-sm text-slate-600 mb-3">
            Заполните опросник слева или выберите один из готовых клинических
            пресетов, затем нажмите «Провести диагностику».
          </p>
          <p className="text-xs text-slate-500">
            Система выполнит восстановление пропусков (ZETBraid), логический
            вывод в experta с факторами уверенности Шортлиффа и сравнение с
            моделями Naive Bayes и SVM.
          </p>
        </div>
      )}

      {!loading && !validationMessage && !error && result && (
        <DiagnosisResultContent result={result} />
      )}
    </div>
  );
});

function DiagnosisResultContent({ result }: { result: DiagnoseResponse }) {
  const es = result.expert_system;
  const ml = result.ml_comparison;
  const imp = result.imputation_details || [];
  const cfPct = Math.round(Math.max(0, Math.min(1, es.confidence)) * 100);
  const organic = es.organic_exclusion;
  const isOrganicAlert = organic.is_organic_suspected;

  const cfEntries = Object.entries(es.cf_scores || {}).sort(
    (a, b) => b[1] - a[1]
  );

  return (
    <div>
      <div className="flex flex-wrap items-baseline justify-between gap-2 mb-3">
        <h2 className="text-lg font-bold text-slate-900">Заключение системы</h2>
        <span className="font-mono-tabular text-xs text-slate-500">
          {result.patient_code} · Консультация #{result.consultation_id}
        </span>
      </div>

      {/* Итоговый вердикт ЭС */}
      <div className="bg-slate-100 border border-slate-200 rounded-lg p-4 mb-3">
        <div className="text-xs text-slate-600 mb-1">
          Вердикт экспертной системы · МКБ-10:{' '}
          <span className="font-mono-tabular font-medium">{es.icd10}</span>
        </div>
        <div className="verdict-title text-xl font-bold text-slate-900 leading-snug">
          {es.diagnosis}
        </div>
        <div className="flex justify-between items-center text-xs mt-3 mb-1.5">
          <span className="text-slate-700 font-medium">
            Фактор уверенности Шортлиффа (CF)
          </span>
          <span className="font-mono-tabular font-bold text-slate-900">
            {es.cf >= 0 ? '+' : ''}
            {Number(es.cf).toFixed(2)} ({cfPct}%)
          </span>
        </div>
        <div
          className="h-2.5 bg-slate-200 rounded-full overflow-hidden"
          role="progressbar"
          aria-valuenow={cfPct}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className="h-full bg-blue-700 transition-all duration-200"
            style={{ width: `${cfPct}%` }}
          />
        </div>
      </div>

      {/* Проверка органической патологии ЦНС */}
      <div
        className={`p-3 rounded-lg border text-sm font-medium mb-4 ${
          isOrganicAlert
            ? 'bg-red-50 border-red-200 text-red-800'
            : 'bg-emerald-50 border-emerald-200 text-emerald-800'
        }`}
      >
        {isOrganicAlert ? '▲ Внимание: ' : '✓ Проверка органики: '}
        {organic.summary}
      </div>

      {/* Сравнение с ML-классификаторами */}
      <div className="mb-4">
        <h3 className="text-base font-bold text-slate-900 mb-2">
          Сравнение с ML-классификаторами
        </h3>
        <div className="divide-y divide-slate-200 border-t border-b border-slate-200">
          <div className="py-2.5 flex items-center justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-slate-900">
                Наивный Байес (BernoulliNB)
              </div>
              <div className="text-xs text-slate-600">{ml.nb_diagnosis}</div>
            </div>
            <div className="text-right font-mono-tabular text-xs shrink-0">
              <div className="font-semibold text-slate-900">
                {Math.round(ml.nb_confidence * 100)}%
              </div>
              <div className="text-slate-500">
                {ml.nb_diagnosis === es.diagnosis
                  ? 'Совпадает с ЭС'
                  : 'Отличается от ЭС'}
              </div>
            </div>
          </div>

          <div className="py-2.5 flex items-center justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-slate-900">
                Метод опорных векторов (SVM, RBF)
              </div>
              <div className="text-xs text-slate-600">{ml.svm_diagnosis}</div>
            </div>
            <div className="text-right font-mono-tabular text-xs shrink-0">
              <div className="font-semibold text-slate-900">
                {Math.round(ml.svm_confidence * 100)}%
              </div>
              <div className="text-slate-500">
                {ml.svm_diagnosis === es.diagnosis
                  ? 'Совпадает с ЭС'
                  : 'Отличается от ЭС'}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Восстановление пропусков ZETBraid */}
      <div className="mb-4">
        <h3 className="text-base font-bold text-slate-900 mb-1">
          Восстановление пропусков (алгоритм ZETBraid)
        </h3>
        {imp.length > 0 ? (
          <>
            <p className="text-xs text-slate-600 mb-2">
              Обработано пропущенных признаков:{' '}
              <strong className="font-mono-tabular">{imp.length}</strong> (метод
              локальной компетентности Н.Г. Загоруйко).
            </p>
            <div className="space-y-2">
              {imp.map((item) => {
                const confPct = Math.round(item.confidence * 100);
                const cols = (item.competent_cols || [])
                  .map((c) => `${c.name} (r=${c.correlation})`)
                  .join(', ');
                return (
                  <div
                    key={item.symptom_id}
                    className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-xs"
                  >
                    <div className="flex flex-wrap justify-between items-baseline gap-x-2 gap-y-1">
                      <strong className="text-slate-900 min-w-0">
                        {item.symptom_name}
                      </strong>
                      <span className="font-mono-tabular text-slate-800">
                        Восстановлено:{' '}
                        <strong>
                          {item.imputed_value === 1 ? 'Да (1)' : 'Нет (0)'}
                        </strong>{' '}
                        · Уверенность {confPct}%
                      </span>
                    </div>
                    {cols && (
                      <div className="text-slate-600 mt-1">
                        Опорные корреляции: {cols}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </>
        ) : (
          <p className="text-xs text-slate-600">
            Пропуски отсутствовали ({result.observed_count} из{' '}
            {result.observed_count + result.missing_count} признаков заполнены
            вручную).
          </p>
        )}
      </div>

      {/* Распределение CF по 6 классам */}
      <div className="mb-4">
        <h3 className="text-base font-bold text-slate-900 mb-2">
          Профиль уверенности по 6 классам (CF)
        </h3>
        <div className="space-y-2">
          {cfEntries.map(([cls, score]) => {
            const barW = Math.round(Math.max(0, score) * 100);
            return (
              <div key={cls}>
                <div className="flex justify-between text-xs mb-0.5">
                  <span className="text-slate-700">{cls}</span>
                  <span className="font-mono-tabular text-slate-900">
                    {score >= 0 ? '+' : ''}
                    {Number(score).toFixed(3)}
                  </span>
                </div>
                <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-700"
                    style={{
                      width: `${barW}%`,
                      opacity: score > 0 ? 0.85 : 0.2,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Трассировка правил и подробный протокол */}
      <div>
        <h3 className="text-base font-bold text-slate-900 mb-2">
          Почему система приняла такое решение
        </h3>
        <div className="divide-y divide-slate-200 mb-3">
          {(es.fired_rules || []).map((rule, idx) => (
            <div key={`${rule.rule_id}-${idx}`} className="py-2.5 text-xs">
              <div className="flex justify-between items-baseline gap-2">
                <strong className="text-slate-900">
                  {rule.rule_id} · {rule.title}
                </strong>
                <span className="font-mono-tabular text-slate-500 shrink-0">
                  ΔCF {rule.delta_cf >= 0 ? '+' : ''}
                  {Number(rule.delta_cf).toFixed(2)} →{' '}
                  {Number(rule.new_cf).toFixed(2)}
                </span>
              </div>
              <div className="text-slate-500 mt-1">
                Класс: {rule.target_diagnosis} · Признаки:{' '}
                {rule.matched_symptoms.length > 0
                  ? rule.matched_symptoms.join(', ')
                  : 'исключающие маркеры'}
              </div>
              <div className="text-slate-700 mt-1">{rule.rationale}</div>
            </div>
          ))}
        </div>

        <details>
          <summary className="text-xs font-medium text-blue-700 hover:underline cursor-pointer">
            Показать полный текстовый протокол объяснения
          </summary>
          <pre className="mt-2 p-3 rounded-lg bg-slate-100 border border-slate-200 font-mono-tabular text-[11px] leading-relaxed whitespace-pre-wrap text-slate-800 max-h-72 overflow-y-auto">
            {es.explanation_text}
          </pre>
        </details>
      </div>
    </div>
  );
}
