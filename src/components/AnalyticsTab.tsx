import { useState } from 'react';
import type {
  BenchmarkModelMetric,
  BenchmarkResponse,
  RankedFeature,
} from '../types/clinical';

interface AnalyticsTabProps {
  data: BenchmarkResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function AnalyticsTab({
  data,
  loading,
  error,
  onRefresh,
}: AnalyticsTabProps) {
  const ds = data?.dataset;
  const tt = data?.test_theory;
  const zet = data?.zet_experiment;
  const models = data?.models ?? [];

  return (
    <section
      id="panel-analytics"
      role="tabpanel"
      aria-labelledby="tab-btn-analytics"
      className="space-y-5"
    >
      {/* Заголовок и KPI */}
      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 mb-1">
              Аналитика и сравнение моделей
            </h1>
            <p className="text-xs sm:text-sm text-slate-600">
              Валидация на синтетической выборке (split 80/20) · Исследование
              устойчивости к 20% пропусков · Информационные веса Ю.И. Журавлева
            </p>
          </div>
          <button
            type="button"
            id="btn-refresh-benchmark"
            onClick={onRefresh}
            disabled={loading}
            className="px-3.5 py-1.5 text-sm font-medium text-slate-900 bg-white border border-slate-300 rounded-lg hover:bg-slate-100 disabled:opacity-60 transition-colors whitespace-nowrap cursor-pointer"
          >
            {loading ? 'Обновление...' : 'Обновить метрики'}
          </button>
        </div>

        {error && (
          <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm mb-4">
            Не удалось загрузить аналитику: {error}
          </div>
        )}

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <KpiTile
            label="Объем выборки"
            value={ds ? `${ds.total_samples} пац.` : '—'}
            sub="6 клинических классов"
          />
          <KpiTile
            label="Минимальный тест Закревского"
            value={tt ? `${tt.minimal_test_size} / ${ds?.num_features ?? 34}` : '—'}
            sub={
              tt
                ? `Разделимость классов: ${Math.round(tt.separability_ratio * 100)}%`
                : 'Разделимость: —'
            }
          />
          <KpiTile
            label="Восстановление ZETBraid"
            value={
              zet ? `${(zet.imputation_cell_accuracy * 100).toFixed(1)}%` : '—'
            }
            sub="Точность по ячейкам (20% пропусков)"
          />
          <KpiTile
            label="Экспресс-опрос"
            value={tt ? `${tt.express_test_size} вопр.` : '—'}
            sub="Ключевых вопросов с макс. весом"
          />
        </div>
      </div>

      {/* Таблица сравнения */}
      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <h2 className="text-base font-bold text-slate-900 mb-3">
          Сводная таблица метрик классификации
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-100 border-b border-slate-300 text-xs font-semibold text-slate-600">
                <th className="py-2.5 px-3 whitespace-nowrap">Модель / Подход</th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">Accuracy</th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">
                  Macro F1-score
                </th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">
                  Инференс (мс/пац.)
                </th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">
                  20% пропусков (без ZET)
                </th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">
                  20% пропусков (с ZETBraid)
                </th>
                <th className="py-2.5 px-3 text-right whitespace-nowrap">
                  Прирост ZETBraid
                </th>
              </tr>
            </thead>
            <tbody id="benchmark-table-body" className="divide-y divide-slate-200 text-sm">
              {models.length === 0 && (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-500">
                    {loading
                      ? 'Загрузка результатов бенчмарка...'
                      : 'Данные бенчмарка недоступны'}
                  </td>
                </tr>
              )}
              {models.map((m) => {
                const gain =
                  (m.acc_missing_20_after_zet - m.acc_missing_20_before_zet) * 100;
                return (
                  <tr key={m.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-semibold text-slate-900">
                      {m.name}
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-tabular">
                      {(m.accuracy * 100).toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-tabular">
                      {(m.macro_f1 * 100).toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-tabular">
                      {Number(m.avg_inference_ms).toFixed(3)} мс
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-tabular">
                      {(m.acc_missing_20_before_zet * 100).toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-tabular font-bold text-slate-900">
                      {(m.acc_missing_20_after_zet * 100).toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-tabular font-semibold text-emerald-700">
                      {gain >= 0 ? '+' : ''}
                      {gain.toFixed(2)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Графики */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="text-base font-bold text-slate-900 mb-1">
            Сравнение точности (Accuracy и Macro F1)
          </h2>
          <p className="text-xs text-slate-600 mb-4">
            Оценка на контрольной выборке без пропусков
          </p>
          <GroupedComparisonChart
            models={models}
            seriesA={{
              label: 'Accuracy (%)',
              color: '#1d4ed8',
              getValue: (m) => Number((m.accuracy * 100).toFixed(2)),
            }}
            seriesB={{
              label: 'Macro F1 (%)',
              color: '#64748b',
              getValue: (m) => Number((m.macro_f1 * 100).toFixed(2)),
            }}
          />
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="text-base font-bold text-slate-900 mb-1">
            Влияние алгоритма ZETBraid при 20% пропусков
          </h2>
          <p className="text-xs text-slate-600 mb-4">
            Точность распознавания до и после восстановления пропущенных
            симптомов
          </p>
          <GroupedComparisonChart
            models={models}
            seriesA={{
              label: '20% пропусков БЕЗ ZETBraid (%)',
              color: '#cbd5e1',
              getValue: (m) =>
                Number((m.acc_missing_20_before_zet * 100).toFixed(2)),
            }}
            seriesB={{
              label: '20% пропусков С ZETBraid (%)',
              color: '#0f766e',
              getValue: (m) =>
                Number((m.acc_missing_20_after_zet * 100).toFixed(2)),
            }}
          />
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <div className="mb-4">
          <h2 className="text-base font-bold text-slate-900 mb-1">
            ТОП-15 симптомов по информационному весу Ю.И. Журавлева
          </h2>
          <p className="text-xs text-slate-600">
            Синим выделены признаки, вошедшие в минимальный тупиковый тест А.Д.
            Закревского
          </p>
        </div>
        <ZhuravlevWeightsChart features={tt?.top_features ?? []} />
      </div>
    </section>
  );
}

function KpiTile({
  label,
  value,
  sub,
}: {
  label: string;
  value: string;
  sub: string;
}) {
  return (
    <div className="bg-slate-100 border border-slate-200 rounded-lg p-3.5">
      <div className="text-xs font-semibold text-slate-600 mb-1">{label}</div>
      <div className="font-mono-tabular text-2xl font-bold text-slate-900">
        {value}
      </div>
      <div className="text-[11px] text-slate-500 mt-0.5">{sub}</div>
    </div>
  );
}

interface SeriesSpec {
  label: string;
  color: string;
  getValue: (m: BenchmarkModelMetric) => number;
}

function GroupedComparisonChart({
  models,
  seriesA,
  seriesB,
}: {
  models: BenchmarkModelMetric[];
  seriesA: SeriesSpec;
  seriesB: SeriesSpec;
}) {
  const [hovered, setHovered] = useState<string | null>(null);

  if (models.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Нет данных для построения графика
      </div>
    );
  }

  const yMin = 70;
  const yMax = 100;
  const yTicks = [70, 75, 80, 85, 90, 95, 100];

  const width = 560;
  const height = 250;
  const padLeft = 44;
  const padRight = 16;
  const padTop = 16;
  const padBottom = 38;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const toY = (val: number) => {
    const clamped = Math.max(yMin, Math.min(yMax, val));
    return padTop + plotH * (1 - (clamped - yMin) / (yMax - yMin));
  };

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3 text-xs text-slate-600">
        <div className="flex flex-wrap items-center gap-4">
          <span className="inline-flex items-center gap-1.5">
            <span
              className="w-3 h-3 rounded-xs inline-block"
              style={{ backgroundColor: seriesA.color }}
            />
            {seriesA.label}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span
              className="w-3 h-3 rounded-xs inline-block"
              style={{ backgroundColor: seriesB.color }}
            />
            {seriesB.label}
          </span>
        </div>
        {hovered && (
          <span className="font-mono-tabular text-slate-900 font-medium">
            {hovered}
          </span>
        )}
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto overflow-visible"
        role="img"
        aria-label={`${seriesA.label} и ${seriesB.label}`}
      >
        {yTicks.map((tick) => {
          const y = toY(tick);
          return (
            <g key={tick}>
              <line
                x1={padLeft}
                y1={y}
                x2={width - padRight}
                y2={y}
                stroke="#e2e8f0"
                strokeWidth={1}
              />
              <text
                x={padLeft - 8}
                y={y + 4}
                textAnchor="end"
                className="fill-slate-500 text-[11px] font-mono-tabular"
              >
                {tick}%
              </text>
            </g>
          );
        })}

        {models.map((m, idx) => {
          const groupW = plotW / models.length;
          const centerX = padLeft + groupW * (idx + 0.5);
          const barW = Math.min(46, groupW * 0.28);
          const gap = 8;

          const valA = seriesA.getValue(m);
          const valB = seriesB.getValue(m);
          const yA = toY(valA);
          const yB = toY(valB);
          const baseY = padTop + plotH;

          return (
            <g key={m.id}>
              <rect
                x={centerX - barW - gap / 2}
                y={yA}
                width={barW}
                height={Math.max(2, baseY - yA)}
                rx={4}
                fill={seriesA.color}
                className="cursor-pointer transition-opacity hover:opacity-85"
                onMouseEnter={() =>
                  setHovered(`${m.short_name}: ${seriesA.label} ${valA}%`)
                }
                onMouseLeave={() => setHovered(null)}
              />
              <text
                x={centerX - barW / 2 - gap / 2}
                y={yA - 5}
                textAnchor="middle"
                className="fill-slate-700 text-[10px] font-mono-tabular font-semibold"
              >
                {valA.toFixed(1)}%
              </text>

              <rect
                x={centerX + gap / 2}
                y={yB}
                width={barW}
                height={Math.max(2, baseY - yB)}
                rx={4}
                fill={seriesB.color}
                className="cursor-pointer transition-opacity hover:opacity-85"
                onMouseEnter={() =>
                  setHovered(`${m.short_name}: ${seriesB.label} ${valB}%`)
                }
                onMouseLeave={() => setHovered(null)}
              />
              <text
                x={centerX + barW / 2 + gap / 2}
                y={yB - 5}
                textAnchor="middle"
                className="fill-slate-700 text-[10px] font-mono-tabular font-semibold"
              >
                {valB.toFixed(1)}%
              </text>

              <text
                x={centerX}
                y={baseY + 20}
                textAnchor="middle"
                className="fill-slate-700 text-[11px] font-medium"
              >
                {m.short_name}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

function ZhuravlevWeightsChart({ features }: { features: RankedFeature[] }) {
  if (features.length === 0) {
    return (
      <div className="py-12 text-center text-sm text-slate-400">
        Нет данных для построения рейтинга признаков
      </div>
    );
  }

  return (
    <div id="chartZhuravlevWeights" className="space-y-2">
      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600 mb-3">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded-xs bg-blue-700 inline-block" />
          Входит в тупиковый тест Закревского
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded-xs bg-slate-400 inline-block" />
          Дополнительный признак
        </span>
      </div>

      {features.map((feat) => {
        const pct = Math.max(0, Math.min(100, feat.weight * 100));
        return (
          <div
            key={feat.id}
            className="grid grid-cols-1 sm:grid-cols-12 items-center gap-2 text-xs"
          >
            <div className="sm:col-span-5 text-slate-800 font-medium truncate">
              {feat.name}
            </div>
            <div className="sm:col-span-6 h-4 bg-slate-100 rounded-sm overflow-hidden">
              <div
                className={`h-full rounded-sm ${
                  feat.in_minimal_test ? 'bg-blue-700' : 'bg-slate-400'
                }`}
                style={{ width: `${pct}%` }}
              />
            </div>
            <div className="sm:col-span-1 text-right font-mono-tabular text-slate-700 font-semibold">
              {feat.weight.toFixed(2)}
            </div>
          </div>
        );
      })}
    </div>
  );
}
