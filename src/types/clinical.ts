export type SymptomValue = 0 | 1 | null;

export type SurveyMode = 'full' | 'express';

export type ActiveTab = 'diagnosis' | 'analytics' | 'history';

export interface SymptomItem {
  id: string;
  name: string;
  domain: string;
  question: string;
  description: string;
  zhuravlev_weight: number;
  in_minimal_test: boolean;
  in_zakrevsky_core?: boolean;
  minimal_test_rank: number | null;
}

export interface DiagnosisMeta {
  id: string;
  name: string;
  icd10: string;
  short_name: string;
  description: string;
  clinical_guidance: string;
}

export interface SymptomsResponse {
  domains: string[];
  diagnoses: DiagnosisMeta[];
  symptoms: SymptomItem[];
  minimal_test_count: number;
  zakrevsky_core_count: number;
}

export interface ClinicalPreset {
  id: string;
  name: string;
  description: string;
  expected_diagnosis: string;
  symptoms: Record<string, SymptomValue>;
}

export interface CompetentColInfo {
  id: string;
  name: string;
  correlation: number;
}

export interface ImputationDetail {
  symptom_id: string;
  symptom_name: string;
  domain: string;
  imputed_value: 0 | 1;
  probability: number;
  confidence: number;
  competent_rows_count: number;
  competent_cols: CompetentColInfo[];
}

export interface FiredRule {
  rule_id: string;
  title: string;
  target_diagnosis: string;
  delta_cf: number;
  prev_cf: number;
  new_cf: number;
  matched_symptoms: string[];
  rationale: string;
}

export interface OrganicExclusion {
  is_organic_suspected: boolean;
  present_organic_markers: string[];
  summary: string;
}

export interface ExpertSystemResult {
  diagnosis: string;
  icd10: string;
  cf: number;
  confidence: number;
  cf_scores: Record<string, number>;
  fired_rules: FiredRule[];
  key_symptoms: Array<{
    id: string;
    name: string;
    domain: string;
    weight: number;
  }>;
  organic_exclusion: OrganicExclusion;
  explanation_text: string;
}

export interface MLComparisonResult {
  nb_diagnosis: string;
  nb_confidence: number;
  nb_probabilities: Record<string, number>;
  svm_diagnosis: string;
  svm_confidence: number;
  svm_probabilities: Record<string, number>;
}

export interface DiagnoseResponse {
  consultation_id: number;
  created_at: string;
  patient_code: string;
  mode: string;
  observed_count: number;
  missing_count: number;
  raw_symptoms: Record<string, SymptomValue>;
  completed_symptoms: Record<string, 0 | 1>;
  imputation_details: ImputationDetail[];
  expert_system: ExpertSystemResult;
  ml_comparison: MLComparisonResult;
}

export interface BenchmarkModelMetric {
  id: string;
  name: string;
  short_name: string;
  accuracy: number;
  macro_f1: number;
  avg_inference_ms: number;
  acc_missing_20_before_zet: number;
  acc_missing_20_after_zet: number;
}

export interface RankedFeature {
  id: string;
  name: string;
  domain: string;
  weight: number;
  in_minimal_test: boolean;
  in_express_test: boolean;
}

export interface BenchmarkResponse {
  dataset: {
    total_samples: number;
    train_samples: number;
    test_samples: number;
    num_features: number;
    num_classes: number;
    class_distribution: Record<string, number>;
  };
  models: BenchmarkModelMetric[];
  zet_experiment: {
    missing_rate: number;
    imputation_cell_accuracy: number;
    avg_imputation_ms: number;
  };
  test_theory: {
    total_features: number;
    minimal_test_size: number;
    minimal_test_features: string[];
    express_test_size: number;
    express_test_features: string[];
    ensemble_tests_count: number;
    separability_ratio: number;
    top_features: RankedFeature[];
  };
}

export interface ConsultationHistoryItem {
  id: number;
  created_at: string;
  patient_code: string;
  es_diagnosis: string;
  es_confidence: number;
  nb_diagnosis: string;
  svm_diagnosis: string;
  missing_count: number;
  raw_symptoms: Record<string, SymptomValue>;
  completed_symptoms: Record<string, 0 | 1>;
  imputation_details: ImputationDetail[];
  explanation_text: string;
}

export interface HistoryResponse {
  consultations: ConsultationHistoryItem[];
  total: number;
}
