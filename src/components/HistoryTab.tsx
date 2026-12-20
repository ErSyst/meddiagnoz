import { useEffect, useMemo, useState } from 'react';
import type { ConsultationHistoryItem } from '../types/clinical';
import {
  filterConsultations,
  formatRussianDateTime,
} from '../utils/clinicalHelpers';

interface HistoryTabProps {
  items: ConsultationHistoryItem[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function HistoryTab({
  items,
  loading,
  error,
  onRefresh,
}: HistoryTabProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedItem, setSelectedItem] =
    useState<ConsultationHistoryItem | null>(null);

  const filtered = useMemo(
    () => filterConsultations(items, searchQuery),
    [items, searchQuery]
  );

  useEffect(() => {
    if (!selectedItem) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelectedItem(null);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [selectedItem]);

  return (
    <section id="panel-history" role="tabpanel" aria-labelledby="tab-btn-history">
      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 mb-1">
              История клинических приемов
            </h1>
            <p className="text-xs sm:text-sm text-slate-600">
              Журнал сохраненных консультаций (SQLite · последние 50 записей)
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <input
              type="search"
              id="history-search-input"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Поиск по коду пациента или диагнозу..."
              className="w-64 sm:w-72 px-3 py-1.5 text-sm text-slate-900 bg-white border border-slate-300 rounded-lg focus:outline-none focus:border-blue-700 focus:ring-2 focus:ring-blue-700/15"
            />
            <button
              type="button"
              id="btn-refresh-history"
              onClick={onRefresh}
              disabled={loading}
              className="px-3.5 py-1.5 text-sm font-medium text-slate-900 bg-white border border-slate-300 rounded-lg hover:bg-slate-100 disabled:opacity-60 transition-colors whitespace-nowrap cursor-pointer"
            >
              {loading ? 'Обновление...' : 'Обновить'}
            </button>
          </div>
        </div>

        {error && (
          <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm mb-4">
            Ошибка загрузки истории: {error}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-100 border-b border-slate-300 text-xs font-semibold text-slate-600">
                <th className="py-2.5 px-3 whitespace-nowrap">ID</th>
                <th className="py-2.5 px-3 whitespace-nowrap">Дата и время</th>
                <th className="py-2.5 px-3 whitespace-nowrap">Код пациента</th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">Пропуски</th>
                <th className="py-2.5 px-3 whitespace-nowrap">Вердикт ЭС</th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">
                  Уверенность (CF)
                </th>
                <th className="py-2.5 px-3 whitespace-nowrap">Naive Bayes</th>
                <th className="py-2.5 px-3 whitespace-nowrap">SVM (RBF)</th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">Детали</th>
              </tr>
            </thead>
            <tbody id="history-table-body" className="divide-y divide-slate-200 text-sm">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-slate-500">
                    {loading
                      ? 'Загрузка истории приемов...'
                      : 'Сохраненные консультации не найдены. Проведите диагностику на первой вкладке.'}
                  </td>
                </tr>
              ) : (
                filtered.map((item) => {
                  const cfPct = Math.round(item.es_confidence * 100);
                  return (
                    <tr key={item.id} className="hover:bg-slate-50">
                      <td className="py-2.5 px-3 font-mono-tabular text-slate-600">
                        #{item.id}
                      </td>
                      <td className="py-2.5 px-3 font-mono-tabular text-xs text-slate-600 whitespace-nowrap">
                        {formatRussianDateTime(item.created_at)}
                      </td>
                      <td className="py-2.5 px-3 font-mono-tabular font-semibold text-slate-900">
                        {item.patient_code}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-tabular">
                        {item.missing_count}
                      </td>
                      <td className="py-2.5 px-3 font-semibold text-slate-900">
                        {item.es_diagnosis}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-tabular">
                        {cfPct}%
                      </td>
                      <td className="py-2.5 px-3 text-xs text-slate-700">
                        {item.nb_diagnosis}
                      </td>
                      <td className="py-2.5 px-3 text-xs text-slate-700">
                        {item.svm_diagnosis}
                      </td>
                      <td className="py-2.5 px-3 text-right">
                        <button
                          type="button"
                          onClick={() => setSelectedItem(item)}
                          className="btn-history-detail px-3 py-1 text-xs font-medium text-slate-900 bg-white border border-slate-300 rounded-md hover:bg-slate-100 whitespace-nowrap cursor-pointer"
                        >
                          Подробнее
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Модальное окно детального просмотра консультации */}
      {selectedItem && (
        <div
          id="historyDetailModal"
          role="dialog"
          aria-modal="true"
          aria-labelledby="historyDetailModalLabel"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          onClick={(e) => {
            if (e.target === e.currentTarget) {
              setSelectedItem(null);
            }
          }}
        >
          <div className="bg-white border border-slate-200 rounded-xl max-w-3xl w-full max-h-[88vh] flex flex-col shadow-lg">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between gap-4">
              <h2
                id="historyDetailModalLabel"
                className="text-base font-bold text-slate-900"
              >
                Протокол консультации #{selectedItem.id} ·{' '}
                {selectedItem.patient_code}
              </h2>
              <button
                type="button"
                aria-label="Закрыть"
                onClick={() => setSelectedItem(null)}
                className="px-2.5 py-1 text-sm text-slate-500 hover:text-slate-900 rounded-md cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="p-5 overflow-y-auto space-y-4">
              <div className="bg-slate-100 border border-slate-200 rounded-lg p-4">
                <div className="text-xs text-slate-600 mb-1">
                  {formatRussianDateTime(selectedItem.created_at)}
                </div>
                <div className="text-lg font-bold text-slate-900">
                  {selectedItem.es_diagnosis}
                </div>
                <div className="font-mono-tabular text-xs text-slate-700 mt-1">
                  Уверенность ЭС: {Math.round(selectedItem.es_confidence * 100)}%
                  · Naive Bayes: {selectedItem.nb_diagnosis} · SVM:{' '}
                  {selectedItem.svm_diagnosis}
                </div>
              </div>

              {selectedItem.imputation_details.length > 0 ? (
                <div>
                  <h3 className="text-sm font-bold text-slate-900 mb-2">
                    Восстановленные пропуски ZETBraid (
                    {selectedItem.imputation_details.length})
                  </h3>
                  <div className="space-y-1.5">
                    {selectedItem.imputation_details.map((d) => (
                      <div
                        key={d.symptom_id}
                        className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-xs"
                      >
                        <strong>{d.symptom_name}</strong>:{' '}
                        {d.imputed_value === 1 ? 'Да (1)' : 'Нет (0)'} (уверенность{' '}
                        {Math.round(d.confidence * 100)}%)
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-600">
                  Пропущенные симптомы отсутствовали.
                </p>
              )}

              <div>
                <h3 className="text-sm font-bold text-slate-900 mb-2">
                  Полный протокол вывода
                </h3>
                <pre className="p-3 rounded-lg bg-slate-100 border border-slate-200 font-mono-tabular text-[11px] leading-relaxed whitespace-pre-wrap text-slate-800 max-h-72 overflow-y-auto">
                  {selectedItem.explanation_text}
                </pre>
              </div>
            </div>

            <div className="px-5 py-3 border-t border-slate-200 flex justify-end">
              <button
                type="button"
                onClick={() => setSelectedItem(null)}
                className="px-4 py-1.5 text-sm font-medium text-slate-900 bg-white border border-slate-300 rounded-lg hover:bg-slate-100 cursor-pointer"
              >
                Закрыть
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
