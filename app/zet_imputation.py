"""
Реализация алгоритма заполнения пропусков ZET / ZETBraid (Н.Г. Загоруйко)
на основе локальной компетентности строк (объектов) и столбцов (признаков).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from app.knowledge_base import SYMPTOM_BY_ID, SYMPTOM_IDS


class ZETBraidImputer:
    """
    Восстанавливает пропущенные значения (None / NaN) в бинарном векторе симптомов
    методом локальной компетентности по строкам и столбцам матрицы «объект-признак».
    """

    def __init__(
        self,
        feature_names: Sequence[str] = SYMPTOM_IDS,
        k_rows: int = 15,
        m_cols: int = 7,
    ) -> None:
        self.feature_names: List[str] = list(feature_names)
        self.k_rows = k_rows
        self.m_cols = m_cols
        self._X: Optional[np.ndarray] = None
        self._means: Optional[np.ndarray] = None
        self._stds: Optional[np.ndarray] = None
        self._corr: Optional[np.ndarray] = None

    def fit(self, X: np.ndarray) -> "ZETBraidImputer":
        """Запоминает обучающую матрицу и вычисляет матрицу межпризнаковых корреляций."""
        X_arr = np.asarray(X, dtype=float)
        if X_arr.ndim != 2 or X_arr.shape[1] != len(self.feature_names):
            raise ValueError(
                f"Ожидалась матрица формы (N, {len(self.feature_names)}), получена {X_arr.shape}"
            )
        self._X = X_arr.copy()
        self._means = np.mean(X_arr, axis=0)
        stds = np.std(X_arr, axis=0)
        self._stds = np.where(stds < 1e-8, 1e-8, stds)

        # Коэффициенты корреляции Пирсона (phi-коэффициент для бинарных признаков)
        centered = X_arr - self._means
        cov = (centered.T @ centered) / max(len(X_arr) - 1, 1)
        denom = np.outer(self._stds, self._stds)
        corr = np.divide(cov, denom, out=np.zeros_like(cov), where=denom > 1e-12)
        np.fill_diagonal(corr, 1.0)
        self._corr = np.clip(corr, -1.0, 1.0)
        return self

    def impute_vector(
        self,
        symptoms: Dict[str, Optional[int]],
    ) -> Tuple[Dict[str, int], List[Dict[str, Any]]]:
        """
        Восстанавливает пропущенные признаки (None) в словаре симптомов.
        Возвращает:
          1) полный бинарный словарь {symptom_id: 0 | 1}
          2) список деталей по каждому восстановленному признаку
        """
        if self._X is None or self._corr is None or self._means is None or self._stds is None:
            raise RuntimeError("ZETBraidImputer должен быть обучен перед вызовом impute_vector.")

        vec = np.array(
            [
                np.nan if symptoms.get(fid) is None else float(int(bool(symptoms[fid])))
                for fid in self.feature_names
            ],
            dtype=float,
        )

        observed_idx = np.where(~np.isnan(vec))[0]
        missing_idx = np.where(np.isnan(vec))[0]

        completed: Dict[str, int] = {}
        for idx, fid in enumerate(self.feature_names):
            if not np.isnan(vec[idx]):
                completed[fid] = int(vec[idx])

        imputation_details: List[Dict[str, Any]] = []

        if len(missing_idx) == 0:
            return completed, imputation_details

        # Если ни один признак не заполнен, возвращаем априорное среднее по выборке
        if len(observed_idx) == 0:
            for j in missing_idx:
                fid = self.feature_names[j]
                prob = float(self._means[j])
                val = 1 if prob >= 0.5 else 0
                conf = round(float(max(prob, 1.0 - prob)), 4)
                completed[fid] = val
                meta = SYMPTOM_BY_ID.get(fid, {})
                imputation_details.append(
                    {
                        "symptom_id": fid,
                        "symptom_name": meta.get("name", fid),
                        "domain": meta.get("domain", ""),
                        "imputed_value": val,
                        "probability": round(prob, 4),
                        "confidence": conf,
                        "competent_rows_count": 0,
                        "competent_cols": [],
                    }
                )
            return completed, imputation_details

        obs_vals = vec[observed_idx]
        X_obs = self._X[:, observed_idx]

        for j in missing_idx:
            fid = self.feature_names[j]
            # 1. Компетентность строк: взвешенное сходство на наблюдаемых признаках
            # Веса признаков зависят от модуля их корреляции с целевым пропуском j
            corr_to_j = np.abs(self._corr[observed_idx, j])
            feat_weights = 0.25 + 0.75 * corr_to_j
            matches = (X_obs == obs_vals).astype(float)
            row_sim = (matches @ feat_weights) / max(float(np.sum(feat_weights)), 1e-8)

            k = min(self.k_rows, len(self._X))
            top_k_idx = np.argpartition(row_sim, -k)[-k:]
            top_k_sims = row_sim[top_k_idx]
            row_weights = np.power(np.clip(top_k_sims, 1e-4, 1.0), 2)
            p_row = float(np.sum(row_weights * self._X[top_k_idx, j]) / np.sum(row_weights))

            # 2. Компетентность столбцов: топ-m коррелирующих наблюдаемых признаков
            abs_corr = np.abs(self._corr[observed_idx, j])
            order = np.argsort(abs_corr)[::-1]
            competent_cols_info: List[Dict[str, Any]] = []
            col_preds: List[float] = []
            col_weights: List[float] = []

            for pos in order[: self.m_cols]:
                c_idx = int(observed_idx[pos])
                r_cj = float(self._corr[c_idx, j])
                if abs(r_cj) < 0.05:
                    continue
                pred_c = self._means[j] + r_cj * (self._stds[j] / self._stds[c_idx]) * (
                    vec[c_idx] - self._means[c_idx]
                )
                pred_c = float(np.clip(pred_c, 0.0, 1.0))
                w_c = r_cj * r_cj
                col_preds.append(pred_c)
                col_weights.append(w_c)

                c_fid = self.feature_names[c_idx]
                c_meta = SYMPTOM_BY_ID.get(c_fid, {})
                competent_cols_info.append(
                    {
                        "id": c_fid,
                        "name": c_meta.get("name", c_fid),
                        "correlation": round(r_cj, 3),
                    }
                )

            if col_preds:
                p_col = float(np.average(col_preds, weights=col_weights))
                mean_col_strength = float(np.mean(col_weights))
                alpha_col = min(0.45, 0.20 + 0.50 * mean_col_strength)
                prob = (1.0 - alpha_col) * p_row + alpha_col * p_col
            else:
                prob = p_row

            prob = float(np.clip(prob, 0.0, 1.0))
            val = 1 if prob >= 0.5 else 0
            conf = float(max(prob, 1.0 - prob))

            completed[fid] = val
            meta = SYMPTOM_BY_ID.get(fid, {})
            imputation_details.append(
                {
                    "symptom_id": fid,
                    "symptom_name": meta.get("name", fid),
                    "domain": meta.get("domain", ""),
                    "imputed_value": val,
                    "probability": round(prob, 4),
                    "confidence": round(conf, 4),
                    "competent_rows_count": k,
                    "competent_cols": competent_cols_info[:3],
                }
            )

        return completed, imputation_details

    def impute_matrix(self, X_missing: np.ndarray) -> np.ndarray:
        """
        Пакетное восстановление матрицы с пропусками (np.nan) для экспериментов и бенчмарка.
        """
        if self._X is None:
            raise RuntimeError("ZETBraidImputer не обучен.")
        X_out = np.array(X_missing, dtype=float, copy=True)
        n_rows = X_out.shape[0]
        for i in range(n_rows):
            row = X_out[i]
            if not np.isnan(row).any():
                continue
            row_dict = {
                fid: (None if np.isnan(row[j]) else int(row[j]))
                for j, fid in enumerate(self.feature_names)
            }
            completed, _ = self.impute_vector(row_dict)
            for j, fid in enumerate(self.feature_names):
                X_out[i, j] = float(completed[fid])
        return X_out
