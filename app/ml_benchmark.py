"""
Обучение и сравнительный бенчмарк моделей машинного обучения (Naive Bayes, SVM)
и логико-тестовой экспертной системы (Закревский–Журавлев + experta),
включая эксперимент с 20% пропущенных симптомов до и после ZETBraid.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB
from sklearn.svm import SVC

from app.expert_system import NeurosisExpertSystem
from app.knowledge_base import DIAGNOSIS_NAMES, SYMPTOM_IDS
from app.test_theory import TestTheoryAnalyzer
from app.zet_imputation import ZETBraidImputer


class MLBenchmarkSuite:
    """
    Инкапсулирует обучение моделей сравнения, запуск бенчмарка и кэширование результатов.
    """

    def __init__(self) -> None:
        self.test_analyzer: TestTheoryAnalyzer = TestTheoryAnalyzer()
        self.zet_imputer: ZETBraidImputer = ZETBraidImputer()
        self.expert_system: NeurosisExpertSystem = NeurosisExpertSystem()
        self.nb_model: BernoulliNB = BernoulliNB(alpha=1.0)
        self.svm_model: SVC = SVC(kernel="rbf", C=2.0, gamma="scale", probability=True, random_state=42)

        self.benchmark_cache: Dict[str, Any] = {}
        self.is_ready: bool = False

    def fit_and_benchmark(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Разделяет данные 80/20, обучает все 3 подхода и вычисляет сравнительные метрики.
        """
        X = df[SYMPTOM_IDS].to_numpy(dtype=int)
        y = df["diagnosis"].to_numpy(dtype=object)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.20, random_state=42, stratify=y
        )

        # 1. Обучение логико-тестового анализатора, ZETBraid и ЭС на train
        train_analyzer = TestTheoryAnalyzer().fit(X_train, y_train)
        train_zet = ZETBraidImputer().fit(X_train)
        train_es = NeurosisExpertSystem(test_analyzer=train_analyzer)

        # 2. Обучение BernoulliNB и SVM (RBF)
        nb_bench = BernoulliNB(alpha=1.0).fit(X_train, y_train)
        svm_bench = SVC(
            kernel="rbf", C=2.0, gamma="scale", probability=True, random_state=42
        ).fit(X_train, y_train)

        # 3. Оценка на чистой тестовой выборке (Accuracy, Macro F1, Latency)
        n_test = len(X_test)

        # 3a. Логико-тестовая ЭС
        t0 = time.perf_counter()
        es_preds = []
        for row in X_test:
            vec_dict = {fid: int(row[j]) for j, fid in enumerate(SYMPTOM_IDS)}
            res = train_es.evaluate(vec_dict)
            es_preds.append(res["diagnosis"])
        es_ms = ((time.perf_counter() - t0) * 1000.0) / max(n_test, 1)

        # 3b. Naive Bayes
        t0 = time.perf_counter()
        nb_preds = nb_bench.predict(X_test)
        nb_ms = ((time.perf_counter() - t0) * 1000.0) / max(n_test, 1)

        # 3c. SVM (RBF)
        t0 = time.perf_counter()
        svm_preds = svm_bench.predict(X_test)
        svm_ms = ((time.perf_counter() - t0) * 1000.0) / max(n_test, 1)

        # 4. Эксперимент с 20% пропущенных симптомов: ДО ZETBraid (заполнение нулями) vs ПОСЛЕ ZETBraid
        rng = np.random.default_rng(123)
        X_test_missing = X_test.astype(float).copy()
        missing_mask = rng.random(X_test_missing.shape) < 0.20
        X_test_missing[missing_mask] = np.nan

        # Базовая обработка пропусков без ZETBraid (отсутствие ответа трактуется как 0)
        X_test_zero_fill = np.where(np.isnan(X_test_missing), 0, X_test_missing).astype(int)

        # Восстановление пропусков алгоритмом ZETBraid
        t_zet_start = time.perf_counter()
        X_test_zet = train_zet.impute_matrix(X_test_missing).astype(int)
        zet_imputation_accuracy = float(
            np.mean(X_test_zet[missing_mask] == X_test[missing_mask])
        )
        zet_ms_per_patient = ((time.perf_counter() - t_zet_start) * 1000.0) / max(n_test, 1)

        def _eval_es(X_mat: np.ndarray) -> List[str]:
            preds = []
            for row in X_mat:
                vec_dict = {fid: int(row[j]) for j, fid in enumerate(SYMPTOM_IDS)}
                preds.append(train_es.evaluate(vec_dict)["diagnosis"])
            return preds

        es_miss_before = _eval_es(X_test_zero_fill)
        es_miss_after = _eval_es(X_test_zet)
        nb_miss_before = nb_bench.predict(X_test_zero_fill)
        nb_miss_after = nb_bench.predict(X_test_zet)
        svm_miss_before = svm_bench.predict(X_test_zero_fill)
        svm_miss_after = svm_bench.predict(X_test_zet)

        models_summary = [
            {
                "id": "expert_system",
                "name": "Логико-тестовая ЭС (Закревский–Журавлев + experta)",
                "short_name": "Экспертная система",
                "accuracy": round(float(accuracy_score(y_test, es_preds)), 4),
                "macro_f1": round(float(f1_score(y_test, es_preds, average="macro")), 4),
                "avg_inference_ms": round(es_ms, 3),
                "acc_missing_20_before_zet": round(float(accuracy_score(y_test, es_miss_before)), 4),
                "acc_missing_20_after_zet": round(float(accuracy_score(y_test, es_miss_after)), 4),
            },
            {
                "id": "naive_bayes",
                "name": "Наивный байесовский классификатор (BernoulliNB)",
                "short_name": "Naive Bayes",
                "accuracy": round(float(accuracy_score(y_test, nb_preds)), 4),
                "macro_f1": round(float(f1_score(y_test, nb_preds, average="macro")), 4),
                "avg_inference_ms": round(nb_ms, 4),
                "acc_missing_20_before_zet": round(float(accuracy_score(y_test, nb_miss_before)), 4),
                "acc_missing_20_after_zet": round(float(accuracy_score(y_test, nb_miss_after)), 4),
            },
            {
                "id": "svm_rbf",
                "name": "Метод опорных векторов (SVM, RBF-ядро)",
                "short_name": "SVM (RBF)",
                "accuracy": round(float(accuracy_score(y_test, svm_preds)), 4),
                "macro_f1": round(float(f1_score(y_test, svm_preds, average="macro")), 4),
                "avg_inference_ms": round(svm_ms, 4),
                "acc_missing_20_before_zet": round(float(accuracy_score(y_test, svm_miss_before)), 4),
                "acc_missing_20_after_zet": round(float(accuracy_score(y_test, svm_miss_after)), 4),
            },
        ]

        # 5. Финальное обучение рабочих моделей на полном датасете для продуктивного инференса
        self.test_analyzer = TestTheoryAnalyzer().fit(X, y)
        self.zet_imputer = ZETBraidImputer().fit(X)
        self.expert_system = NeurosisExpertSystem(test_analyzer=self.test_analyzer)
        self.nb_model = BernoulliNB(alpha=1.0).fit(X, y)
        self.svm_model = SVC(
            kernel="rbf", C=2.0, gamma="scale", probability=True, random_state=42
        ).fit(X, y)

        class_distribution = {
            cls_name: int(np.sum(y == cls_name)) for cls_name in DIAGNOSIS_NAMES
        }

        self.benchmark_cache = {
            "dataset": {
                "total_samples": int(len(df)),
                "train_samples": int(len(X_train)),
                "test_samples": int(len(X_test)),
                "num_features": len(SYMPTOM_IDS),
                "num_classes": len(DIAGNOSIS_NAMES),
                "class_distribution": class_distribution,
            },
            "models": models_summary,
            "zet_experiment": {
                "missing_rate": 0.20,
                "imputation_cell_accuracy": round(zet_imputation_accuracy, 4),
                "avg_imputation_ms": round(zet_ms_per_patient, 3),
            },
            "test_theory": self.test_analyzer.get_summary(),
        }
        self.is_ready = True
        return self.benchmark_cache

    def predict_ml_models(self, completed_symptoms: Dict[str, int]) -> Dict[str, Any]:
        """
        Выполняет инференс BernoulliNB и SVM (RBF) по восстановленному бинарному вектору.
        """
        if not self.is_ready:
            raise RuntimeError("Модели не обучены.")

        x_vec = np.array([[int(completed_symptoms[fid]) for fid in SYMPTOM_IDS]], dtype=int)

        nb_probs_arr = self.nb_model.predict_proba(x_vec)[0]
        nb_classes = list(self.nb_model.classes_)
        nb_probs = {str(c): round(float(p), 4) for c, p in zip(nb_classes, nb_probs_arr)}
        nb_diag = str(nb_classes[int(np.argmax(nb_probs_arr))])

        svm_probs_arr = self.svm_model.predict_proba(x_vec)[0]
        svm_classes = list(self.svm_model.classes_)
        svm_probs = {str(c): round(float(p), 4) for c, p in zip(svm_classes, svm_probs_arr)}
        svm_diag = str(svm_classes[int(np.argmax(svm_probs_arr))])

        return {
            "nb_diagnosis": nb_diag,
            "nb_confidence": round(float(np.max(nb_probs_arr)), 4),
            "nb_probabilities": nb_probs,
            "svm_diagnosis": svm_diag,
            "svm_confidence": round(float(np.max(svm_probs_arr)), 4),
            "svm_probabilities": svm_probs,
        }
