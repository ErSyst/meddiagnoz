"""
Реализация логико-тестового подхода А.Д. Закревского и Ю.И. Журавлева:
- Построение сокращенного / тупикового диагностического теста (жадно-тупиковый алгоритм)
- Расчет информационных весов признаков по Ю.И. Журавлеву
- Отбор ключевых вопросов для экспресс-опроса
- Алгоритм вычисления оценок (АВО) для классификации по системе тупиковых тестов
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from app.knowledge_base import DIAGNOSIS_NAMES, SYMPTOM_BY_ID, SYMPTOM_IDS


class TestTheoryAnalyzer:
    """
    Логико-тестовый анализатор и классификатор Закревского–Журавлева.
    """

    def __init__(
        self,
        feature_names: Sequence[str] = SYMPTOM_IDS,
        class_names: Sequence[str] = DIAGNOSIS_NAMES,
        minimal_test_target_size: int = 14,
        n_ensemble_tests: int = 5,
    ) -> None:
        self.feature_names: List[str] = list(feature_names)
        self.class_names: List[str] = list(class_names)
        self.minimal_test_target_size = minimal_test_target_size
        self.n_ensemble_tests = n_ensemble_tests

        self.minimal_test_indices: List[int] = []
        self.minimal_test_features: List[str] = []
        self.express_test_features: List[str] = []
        self.dead_end_tests: List[List[int]] = []
        self.zhuravlev_weights: Dict[str, float] = {}
        self.zhuravlev_weights_vec: np.ndarray = np.ones(len(self.feature_names), dtype=float)
        self.separability_ratio: float = 1.0

        self._X_ref: Optional[np.ndarray] = None
        self._y_ref: Optional[np.ndarray] = None
        self._class_indices: Dict[str, np.ndarray] = {}

    def _sample_representative_subset(
        self, X: np.ndarray, y: np.ndarray, max_per_class: int = 35
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Отбирает сбалансированную представительную подвыборку для построения таблицы различий."""
        rng = np.random.default_rng(42)
        chosen: List[int] = []
        for cls_name in self.class_names:
            idx = np.where(y == cls_name)[0]
            if len(idx) > max_per_class:
                idx = rng.choice(idx, size=max_per_class, replace=False)
            chosen.extend(idx.tolist())
        chosen_arr = np.array(chosen, dtype=int)
        return X[chosen_arr], y[chosen_arr]

    def _build_difference_matrix(
        self, X_sub: np.ndarray, y_sub: np.ndarray
    ) -> Tuple[np.ndarray, float]:
        """
        Формирует бинарную матрицу различий между объектами разных классов:
        строка p соответствует паре (i, j) с y_i != y_j, где значение d = |X_i,d - X_j,d|.
        """
        n = len(X_sub)
        idx_i, idx_j = np.triu_indices(n, k=1)
        diff_class_mask = y_sub[idx_i] != y_sub[idx_j]
        p_i = idx_i[diff_class_mask]
        p_j = idx_j[diff_class_mask]

        diff_mat = (X_sub[p_i] != X_sub[p_j]).astype(np.uint8)
        coverable_mask = diff_mat.sum(axis=1) > 0
        coverable_ratio = float(np.mean(coverable_mask)) if len(coverable_mask) > 0 else 1.0
        return diff_mat[coverable_mask], coverable_ratio

    def _find_dead_end_test(
        self,
        diff_mat: np.ndarray,
        penalties: Optional[np.ndarray] = None,
    ) -> List[int]:
        """
        Жадный алгоритм А.Д. Закревского + редукция до тупикового теста:
        1) На каждом шаге выбирается признак, разделяющий максимум непокрытых пар.
        2) Выполняется проверка на избыточность: удаляются признаки, без которых
           сохраняется 100% разделимость матрицы различий.
        """
        n_pairs, n_features = diff_mat.shape
        if n_pairs == 0:
            return list(range(min(self.minimal_test_target_size, n_features)))

        uncovered = np.ones(n_pairs, dtype=bool)
        selected: List[int] = []
        used = np.zeros(n_features, dtype=bool)
        penalty_vec = penalties if penalties is not None else np.ones(n_features, dtype=float)

        while np.any(uncovered):
            # Число непокрытых пар, разделяемых каждым признаком
            gains = diff_mat[uncovered].sum(axis=0).astype(float)
            gains[used] = -1.0
            scored_gains = gains / penalty_vec
            best_feat = int(np.argmax(scored_gains))
            if gains[best_feat] <= 0:
                break
            selected.append(best_feat)
            used[best_feat] = True
            uncovered &= (diff_mat[:, best_feat] == 0)

        # Проверка на тупиковость (удаление избыточных признаков)
        reduced = list(selected)
        for feat in reversed(selected):
            candidate = [f for f in reduced if f != feat]
            if not candidate:
                continue
            if np.all(diff_mat[:, candidate].sum(axis=1) > 0):
                reduced = candidate

        return reduced

    def fit(self, X: np.ndarray, y: Sequence[str]) -> "TestTheoryAnalyzer":
        """Строит серию тупиковых тестов, вычисляет веса Журавлева и формирует экспресс-тест."""
        X_arr = np.asarray(X, dtype=int)
        y_arr = np.asarray(y, dtype=object)

        self._X_ref = X_arr
        self._y_ref = y_arr
        self._class_indices = {c: np.where(y_arr == c)[0] for c in self.class_names}

        X_sub, y_sub = self._sample_representative_subset(X_arr, y_arr, max_per_class=32)
        diff_mat, coverable_ratio = self._build_difference_matrix(X_sub, y_sub)
        self.separability_ratio = round(coverable_ratio, 4)

        n_features = len(self.feature_names)
        penalties = np.ones(n_features, dtype=float)
        tests: List[List[int]] = []

        for _ in range(self.n_ensemble_tests):
            t_idx = self._find_dead_end_test(diff_mat, penalties=penalties)
            tests.append(t_idx)
            # Мягкий штраф за повторное использование для получения разнообразных опорных множеств
            for f in t_idx:
                penalties[f] *= 1.45

        self.dead_end_tests = tests
        self.minimal_test_indices = tests[0]
        self.minimal_test_features = [self.feature_names[i] for i in self.minimal_test_indices]

        # Информационные веса Ю.И. Журавлева:
        # сочетание частоты вхождения в тупиковые тесты и разделяющей способности на таблице различий
        freq = np.zeros(n_features, dtype=float)
        for t in tests:
            for f in t:
                freq[f] += 1.0 / len(tests)

        if len(diff_mat) > 0:
            sep_power = diff_mat.mean(axis=0).astype(float)
        else:
            sep_power = np.ones(n_features, dtype=float)

        # Межклассовая дисперсия / дискриминативность Фишера
        class_means = np.array(
            [X_arr[self._class_indices[c]].mean(axis=0) for c in self.class_names if len(self._class_indices[c]) > 0]
        )
        inter_class_var = np.var(class_means, axis=0)

        raw_weights = 0.50 * freq + 0.30 * (sep_power / max(float(sep_power.max()), 1e-8)) + 0.20 * (
            inter_class_var / max(float(inter_class_var.max()), 1e-8)
        )
        # Нормировка в [0.05, 1.0] для наглядности и устойчивости АВО
        max_w = max(float(raw_weights.max()), 1e-8)
        norm_weights = np.clip(raw_weights / max_w, 0.05, 1.0)

        self.zhuravlev_weights_vec = norm_weights
        self.zhuravlev_weights = {
            fid: round(float(norm_weights[i]), 4) for i, fid in enumerate(self.feature_names)
        }

        # Экспресс-опрос (ТОП-14 вопросов): берем признаки минимального теста Закревского,
        # при необходимости дополняем наиболее весомыми признаками по Журавлеву
        ranked_all = sorted(
            range(n_features),
            key=lambda i: self.zhuravlev_weights_vec[i],
            reverse=True,
        )
        express_idx: List[int] = []
        for i in sorted(
            self.minimal_test_indices,
            key=lambda idx: self.zhuravlev_weights_vec[idx],
            reverse=True,
        ):
            if i not in express_idx:
                express_idx.append(i)
        for i in ranked_all:
            if len(express_idx) >= self.minimal_test_target_size:
                break
            if i not in express_idx:
                express_idx.append(i)

        express_idx = express_idx[: self.minimal_test_target_size]
        self.express_test_features = [self.feature_names[i] for i in express_idx]
        return self

    def predict_proba_abo(self, X: np.ndarray) -> np.ndarray:
        """
        Алгоритм вычисления оценок (АВО) Ю.И. Журавлева по опорным множествам (тупиковым тестам).
        """
        if self._X_ref is None or self._y_ref is None:
            raise RuntimeError("TestTheoryAnalyzer не обучен.")

        X_arr = np.asarray(X, dtype=float)
        if X_arr.ndim == 1:
            X_arr = X_arr.reshape(1, -1)

        n_samples = X_arr.shape[0]
        n_classes = len(self.class_names)
        scores = np.zeros((n_samples, n_classes), dtype=float)

        for t_idx in self.dead_end_tests:
            t_arr = np.array(t_idx, dtype=int)
            w_t = self.zhuravlev_weights_vec[t_arr]
            w_sum = max(float(np.sum(w_t)), 1e-8)

            X_q = X_arr[:, t_arr]
            for c_idx, cls_name in enumerate(self.class_names):
                cls_rows = self._class_indices[cls_name]
                if len(cls_rows) == 0:
                    continue
                X_c = self._X_ref[cls_rows][:, t_arr]
                # Взвешенная близость каждого объекта к эталонам класса c на опорном множестве T
                # shape: (n_samples, n_cls_rows, len(t_arr)) -> weighted match in [0, 1]
                eq = (X_q[:, None, :] == X_c[None, :, :]).astype(float)
                sim = (eq @ w_t) / w_sum
                # Пороговое/экспоненциальное голосование АВО (усиливает точные совпадения)
                gamma = np.mean(np.power(sim, 4), axis=1)
                scores[:, c_idx] += gamma

        # Нормировка в вероятностные оценки по классам
        row_sums = scores.sum(axis=1, keepdims=True)
        probs = np.divide(
            scores,
            row_sums,
            out=np.full_like(scores, 1.0 / n_classes),
            where=row_sums > 1e-12,
        )
        return probs

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Возвращает предсказанные названия диагнозов по АВО."""
        probs = self.predict_proba_abo(X)
        best_idx = np.argmax(probs, axis=1)
        return np.array([self.class_names[i] for i in best_idx], dtype=object)

    def get_ranked_features(self, top_n: Optional[int] = None) -> List[Dict[str, Any]]:
        """Возвращает признаки, отсортированные по убыванию информационного веса Ю.И. Журавлева."""
        express_set = set(self.express_test_features)
        minimal_set = set(self.minimal_test_features)
        items = []
        for fid in self.feature_names:
            meta = SYMPTOM_BY_ID.get(fid, {})
            items.append(
                {
                    "id": fid,
                    "name": meta.get("name", fid),
                    "domain": meta.get("domain", ""),
                    "weight": self.zhuravlev_weights.get(fid, 0.0),
                    "in_minimal_test": fid in minimal_set,
                    "in_express_test": fid in express_set,
                }
            )
        items.sort(key=lambda x: x["weight"], reverse=True)
        if top_n is not None:
            return items[:top_n]
        return items

    def get_summary(self) -> Dict[str, Any]:
        """Сводная информация о построенном минимальном тесте Закревского и весах Журавлева."""
        return {
            "total_features": len(self.feature_names),
            "minimal_test_size": len(self.minimal_test_features),
            "minimal_test_features": self.minimal_test_features,
            "express_test_size": len(self.express_test_features),
            "express_test_features": self.express_test_features,
            "ensemble_tests_count": len(self.dead_end_tests),
            "separability_ratio": self.separability_ratio,
            "top_features": self.get_ranked_features(top_n=15),
        }
