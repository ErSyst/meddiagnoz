import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildEmptyAnswers,
  countAnswerStats,
  fillMissingAnswersAsZero,
  filterConsultations,
  generateDefaultPatientCode,
  getVisibleSymptoms,
} from './clinicalHelpers';
import type { ConsultationHistoryItem, SymptomItem } from '../types/clinical';

const SAMPLE_SYMPTOMS: SymptomItem[] = [
  {
    id: 's1',
    name: 'Раздражительная слабость',
    domain: 'Астено-эмоциональные',
    question: 'Q1',
    description: 'D1',
    zhuravlev_weight: 0.98,
    in_minimal_test: true,
    minimal_test_rank: 2,
  },
  {
    id: 's2',
    name: 'Навязчивые мысли',
    domain: 'Обсессивно-фобические',
    question: 'Q2',
    description: 'D2',
    zhuravlev_weight: 0.72,
    in_minimal_test: false,
    minimal_test_rank: null,
  },
  {
    id: 's3',
    name: 'Снижение концентрации',
    domain: 'Астено-эмоциональные',
    question: 'Q3',
    description: 'D3',
    zhuravlev_weight: 1.0,
    in_minimal_test: true,
    minimal_test_rank: 1,
  },
];

test('getVisibleSymptoms returns ordered minimal test in express mode', () => {
  const full = getVisibleSymptoms(SAMPLE_SYMPTOMS, 'full');
  assert.equal(full.length, 3);

  const express = getVisibleSymptoms(SAMPLE_SYMPTOMS, 'express');
  assert.deepEqual(
    express.map((s) => s.id),
    ['s3', 's1']
  );
});

test('countAnswerStats and fillMissingAnswersAsZero calculate counts accurately', () => {
  const empty = buildEmptyAnswers(SAMPLE_SYMPTOMS);
  const statsEmpty = countAnswerStats(SAMPLE_SYMPTOMS, SAMPLE_SYMPTOMS, empty);
  assert.equal(statsEmpty.hasAnyAnswer, false);
  assert.equal(statsEmpty.missingTotal, 3);

  const partial = { ...empty, s1: 1 as const };
  const expressList = getVisibleSymptoms(SAMPLE_SYMPTOMS, 'express');
  const filledExpress = fillMissingAnswersAsZero(expressList, partial);
  assert.equal(filledExpress.s1, 1);
  assert.equal(filledExpress.s3, 0);
  assert.equal(filledExpress.s2, null);

  const statsAfter = countAnswerStats(SAMPLE_SYMPTOMS, expressList, filledExpress);
  assert.equal(statsAfter.filledVisible, 2);
  assert.equal(statsAfter.missingTotal, 1);
  assert.equal(statsAfter.hasAnyAnswer, true);
});

test('filterConsultations filters by patient code or diagnosis', () => {
  const items: ConsultationHistoryItem[] = [
    {
      id: 1,
      created_at: '2026-12-13T08:00:00Z',
      patient_code: 'ПАЦ-101',
      es_diagnosis: 'Неврастения',
      es_confidence: 0.91,
      nb_diagnosis: 'Неврастения',
      svm_diagnosis: 'Неврастения',
      missing_count: 0,
      raw_symptoms: {},
      completed_symptoms: {},
      imputation_details: [],
      explanation_text: '',
    },
    {
      id: 2,
      created_at: '2026-12-13T08:05:00Z',
      patient_code: 'ПАЦ-202',
      es_diagnosis: 'Органическое поражение ЦНС',
      es_confidence: 0.99,
      nb_diagnosis: 'Органическое поражение ЦНС',
      svm_diagnosis: 'Органическое поражение ЦНС',
      missing_count: 2,
      raw_symptoms: {},
      completed_symptoms: {},
      imputation_details: [],
      explanation_text: '',
    },
  ];

  assert.equal(filterConsultations(items, 'пац-202').length, 1);
  assert.equal(filterConsultations(items, 'неврастения').length, 1);
  assert.equal(filterConsultations(items, '').length, 2);
});

test('generateDefaultPatientCode formats deterministic prefix', () => {
  const code = generateDefaultPatientCode(new Date('2026-12-13T09:05:07'));
  assert.equal(code, 'ПАЦ-090507');
});
