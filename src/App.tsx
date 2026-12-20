import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  fetchBenchmark,
  fetchHistory,
  fetchPresets,
  fetchSymptoms,
  postDiagnose,
} from './api/client';
import { AnalyticsTab } from './components/AnalyticsTab';
import { DiagnosisTab } from './components/DiagnosisTab';
import { Header } from './components/Header';
import { HistoryTab } from './components/HistoryTab';
import type {
  ActiveTab,
  BenchmarkResponse,
  ClinicalPreset,
  ConsultationHistoryItem,
  DiagnoseResponse,
  SurveyMode,
  SymptomItem,
  SymptomValue,
} from './types/clinical';
import {
  buildEmptyAnswers,
  countAnswerStats,
  fillMissingAnswersAsZero,
  generateDefaultPatientCode,
  getVisibleSymptoms,
} from './utils/clinicalHelpers';

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('diagnosis');
  const [mode, setMode] = useState<SurveyMode>('full');
  const [domains, setDomains] = useState<string[]>([]);
  const [symptoms, setSymptoms] = useState<SymptomItem[]>([]);
  const [presets, setPresets] = useState<ClinicalPreset[]>([]);
  const [minimalTestCount, setMinimalTestCount] = useState<number>(14);
  const [answers, setAnswers] = useState<Record<string, SymptomValue>>({});
  const [activePresetId, setActivePresetId] = useState<string | null>(null);
  const [patientCode, setPatientCode] = useState<string>(() =>
    generateDefaultPatientCode()
  );

  const [loadingInit, setLoadingInit] = useState<boolean>(true);
  const [initError, setInitError] = useState<string | null>(null);

  const [diagnoseResult, setDiagnoseResult] = useState<DiagnoseResponse | null>(
    null
  );
  const [diagnosing, setDiagnosing] = useState<boolean>(false);
  const [diagnoseError, setDiagnoseError] = useState<string | null>(null);
  const [validationMessage, setValidationMessage] = useState<string | null>(
    null
  );

  const [benchmarkData, setBenchmarkData] = useState<BenchmarkResponse | null>(
    null
  );
  const [loadingBenchmark, setLoadingBenchmark] = useState<boolean>(false);
  const [benchmarkError, setBenchmarkError] = useState<string | null>(null);

  const [historyItems, setHistoryItems] = useState<ConsultationHistoryItem[]>(
    []
  );
  const [loadingHistory, setLoadingHistory] = useState<boolean>(false);
  const [historyError, setHistoryError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setLoadingInit(true);
        const [symData, presetData] = await Promise.all([
          fetchSymptoms(),
          fetchPresets(),
        ]);
        if (!active) return;
        setDomains(symData.domains || []);
        setSymptoms(symData.symptoms || []);
        setMinimalTestCount(symData.minimal_test_count || 14);
        setPresets(presetData.presets || []);
        setAnswers(buildEmptyAnswers(symData.symptoms || []));
        setInitError(null);
      } catch (err) {
        if (!active) return;
        setInitError((err as Error).message);
      } finally {
        if (active) setLoadingInit(false);
      }
    })();

    return () => {
      active = false;
    };
  }, []);

  const loadBenchmark = useCallback(async (force = false) => {
    setBenchmarkData((prev) => {
      if (prev && !force) return prev;
      return prev;
    });
    try {
      setLoadingBenchmark(true);
      setBenchmarkError(null);
      const data = await fetchBenchmark();
      setBenchmarkData(data);
    } catch (err) {
      setBenchmarkError((err as Error).message);
    } finally {
      setLoadingBenchmark(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    try {
      setLoadingHistory(true);
      setHistoryError(null);
      const data = await fetchHistory();
      setHistoryItems(data.consultations || []);
    } catch (err) {
      setHistoryError((err as Error).message);
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  const handleSelectTab = (tab: ActiveTab) => {
    setActiveTab(tab);
    if (tab === 'analytics' && !benchmarkData) {
      void loadBenchmark(false);
    } else if (tab === 'history') {
      void loadHistory();
    }
  };

  const handleSelectPreset = (presetId: string) => {
    const preset = presets.find((p) => p.id === presetId);
    if (!preset) return;
    setActivePresetId(preset.id);
    setValidationMessage(null);
    const nextAnswers: Record<string, SymptomValue> = {};
    for (const s of symptoms) {
      const val = preset.symptoms[s.id];
      nextAnswers[s.id] = val === undefined ? null : val;
    }
    setAnswers(nextAnswers);
  };

  const handleAnswerChange = (symptomId: string, val: SymptomValue) => {
    setActivePresetId(null);
    setValidationMessage(null);
    setAnswers((prev) => ({ ...prev, [symptomId]: val }));
  };

  const visibleSymptoms = useMemo(
    () => getVisibleSymptoms(symptoms, mode),
    [symptoms, mode]
  );

  const handleFillRemainingNo = () => {
    setValidationMessage(null);
    setAnswers((prev) => fillMissingAnswersAsZero(visibleSymptoms, prev));
  };

  const handleResetAll = () => {
    setActivePresetId(null);
    setValidationMessage(null);
    setAnswers(buildEmptyAnswers(symptoms));
  };

  const handleNewPatient = () => {
    setActivePresetId(null);
    setValidationMessage(null);
    setDiagnoseError(null);
    setDiagnoseResult(null);
    setAnswers(buildEmptyAnswers(symptoms));
    setPatientCode(generateDefaultPatientCode());
    setActiveTab('diagnosis');
  };

  const handleRunDiagnosis = async () => {
    const { hasAnyAnswer } = countAnswerStats(
      symptoms,
      visibleSymptoms,
      answers
    );
    if (!hasAnyAnswer) {
      setValidationMessage(
        'Необходимо заполнить хотя бы один симптом («Да» или «Нет») перед запуском диагностики.'
      );
      return;
    }

    setValidationMessage(null);
    setDiagnoseError(null);
    setDiagnosing(true);

    try {
      const response = await postDiagnose({
        symptoms: answers,
        patient_code: patientCode.trim() || null,
        mode,
      });
      setDiagnoseResult(response);
    } catch (err) {
      setDiagnoseError((err as Error).message);
    } finally {
      setDiagnosing(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Header
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        onNewPatient={handleNewPatient}
      />

      <main className="max-w-[1320px] mx-auto px-4 sm:px-6 py-6">
        {activeTab === 'diagnosis' && (
          <DiagnosisTab
            domains={domains}
            symptoms={symptoms}
            presets={presets}
            minimalTestCount={minimalTestCount}
            mode={mode}
            patientCode={patientCode}
            answers={answers}
            activePresetId={activePresetId}
            loadingData={loadingInit}
            dataError={initError}
            diagnoseResult={diagnoseResult}
            diagnosing={diagnosing}
            diagnoseError={diagnoseError}
            validationMessage={validationMessage}
            onModeChange={setMode}
            onPatientCodeChange={setPatientCode}
            onSelectPreset={handleSelectPreset}
            onAnswerChange={handleAnswerChange}
            onFillRemainingNo={handleFillRemainingNo}
            onResetAll={handleResetAll}
            onRunDiagnosis={handleRunDiagnosis}
          />
        )}

        {activeTab === 'analytics' && (
          <AnalyticsTab
            data={benchmarkData}
            loading={loadingBenchmark}
            error={benchmarkError}
            onRefresh={() => void loadBenchmark(true)}
          />
        )}

        {activeTab === 'history' && (
          <HistoryTab
            items={historyItems}
            loading={loadingHistory}
            error={historyError}
            onRefresh={() => void loadHistory()}
          />
        )}
      </main>
    </div>
  );
}
