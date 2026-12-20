"""
Генератор синтетической клинической выборки пациентов для обучения и валидации
моделей дифференциальной диагностики неврозов.
Учитывает вероятностные профили Свядоща/Снежневского и правила клинической сопряженности.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from app.knowledge_base import (
    DIAGNOSIS_NAMES,
    ORGANIC_SYMPTOM_IDS,
    SYMPTOM_IDS,
    SYMPTOM_PROBABILITIES,
)

DEFAULT_DATASET_PATH = Path("data/synthetic_patients.csv")


def _apply_clinical_consistency_rules(row: Dict[str, int], diagnosis: str, rng: np.random.Generator) -> Dict[str, int]:
    """
    Корректирует синтетический профиль пациента, исключая клинически
    несовместимые комбинации и усиливая реальные синдромальные связи.
    """
    # 1. Взаимоисключение наличия и отсутствия психогенного триггера
    if row["psychogenic_trigger"] == 1 and row["no_psychogenic_trigger"] == 1:
        if diagnosis == "Органическое поражение ЦНС":
            row["psychogenic_trigger"] = 0
        else:
            row["no_psychogenic_trigger"] = 0

    # 2. Чистые неврозы и норма не должны иметь подтвержденных органических маркеров ЦНС
    if diagnosis != "Органическое поражение ЦНС":
        row["focal_neurological_deficit"] = 0
        row["pathological_reflexes"] = 0
        row["mri_eeg_organic_changes"] = 0
        if diagnosis != "Истерический невроз":
            row["seizures_loss_consciousness"] = 0
    else:
        # При органике гарантируем минимум 2 объективных органических маркера
        org_markers = [
            "focal_neurological_deficit",
            "pathological_reflexes",
            "seizures_loss_consciousness",
            "severe_cognitive_decline",
            "mri_eeg_organic_changes",
        ]
        if sum(row[m] for m in org_markers) < 2:
            chosen = rng.choice(org_markers, size=2, replace=False)
            for m in chosen:
                row[str(m)] = 1
        row["no_psychogenic_trigger"] = 1
        row["psychogenic_trigger"] = 0

    # 3. Неврастения: сопряженность раздражительной слабости и истощаемости
    if diagnosis == "Неврастения":
        if row["irritable_weakness"] == 1 and rng.random() < 0.85:
            row["rapid_exhaustion"] = 1
        if row["rapid_exhaustion"] == 1 and row["neurasthenic_helmet"] == 0 and rng.random() < 0.70:
            row["neurasthenic_helmet"] = 1
        row["obsessive_rituals"] = 0
        row["functional_paresis_aphonia"] = 0

    # 4. Истерический невроз: конверсионная связка без пирамидной органики
    if diagnosis == "Истерический невроз":
        if row["functional_paresis_aphonia"] == 1:
            row["pathological_reflexes"] = 0
            row["focal_neurological_deficit"] = 0
            if rng.random() < 0.80:
                row["theatrical_behavior"] = 1
                row["suggestibility"] = 1
        if row["theatrical_behavior"] == 1 and row["globus_hystericus"] == 0 and rng.random() < 0.65:
            row["globus_hystericus"] = 1
        row["obsessive_rituals"] = 0

    # 5. Невроз навязчивых состояний (ОКР): сцепление обсессий, борьбы и ритуалов
    if diagnosis == "Невроз навязчивых состояний":
        if row["obsessive_rituals"] == 1:
            row["obsessive_thoughts"] = 1
            if rng.random() < 0.85:
                row["internal_struggle"] = 1
            if rng.random() < 0.80:
                row["magical_thinking"] = 1
        if row["obsessive_thoughts"] == 1 and rng.random() < 0.85:
            row["critical_insight"] = 1
        row["functional_paresis_aphonia"] = 0

    # 6. Соматоформная вегетативная дисфункция: полисистемность (минимум 3 вегетативных признака)
    if diagnosis == "Соматоформная вегетативная дисфункция (СВД)":
        veg_features = [
            "tachycardia_cardialgia",
            "bp_lability",
            "hyperventilation",
            "gi_dysfunction",
            "thermoneurosis",
            "dizziness_syncope",
            "hyperhidrosis_paresthesia",
        ]
        active_veg = sum(row[v] for v in veg_features)
        if active_veg < 3:
            candidates = [v for v in veg_features if row[v] == 0]
            need = min(3 - active_veg, len(candidates))
            for v in rng.choice(candidates, size=need, replace=False):
                row[str(v)] = 1
        row["obsessive_rituals"] = 0
        row["functional_paresis_aphonia"] = 0

    # 7. Норма: не более 2 легких неспецифических проявлений и 0 осевых симптомов
    if diagnosis == "Норма":
        core_pathological = [
            "irritable_weakness",
            "obsessive_thoughts",
            "obsessive_rituals",
            "internal_struggle",
            "magical_thinking",
            "theatrical_behavior",
            "globus_hystericus",
            "functional_paresis_aphonia",
            "selective_amnesia",
            *ORGANIC_SYMPTOM_IDS,
        ]
        for feat in core_pathological:
            row[feat] = 0
        # Ограничим общее число случайных фоновых жалоб
        active_other = [s for s in SYMPTOM_IDS if s != "critical_insight" and row[s] == 1]
        if len(active_other) > 2:
            drop = rng.choice(active_other, size=len(active_other) - 2, replace=False)
            for s in drop:
                row[str(s)] = 0
        row["critical_insight"] = 1

    return row


def generate_synthetic_dataset(
    n_samples: int = 900,
    seed: int = 42,
    output_path: Path | str = DEFAULT_DATASET_PATH,
) -> pd.DataFrame:
    """
    Генерирует сбалансированный датасет пациентов (минимум 600 строк) и сохраняет в CSV.
    """
    if n_samples < 600:
        raise ValueError("Размер синтетического датасета должен быть не менее 600 записей.")

    rng = np.random.default_rng(seed)
    n_classes = len(DIAGNOSIS_NAMES)
    per_class = n_samples // n_classes
    remainder = n_samples % n_classes

    records: List[Dict[str, object]] = []
    patient_idx = 1

    for idx, diagnosis in enumerate(DIAGNOSIS_NAMES):
        count = per_class + (1 if idx < remainder else 0)
        probs = SYMPTOM_PROBABILITIES[diagnosis]

        for _ in range(count):
            row: Dict[str, int] = {
                sid: int(rng.random() < probs[sid]) for sid in SYMPTOM_IDS
            }
            row = _apply_clinical_consistency_rules(row, diagnosis, rng)
            record: Dict[str, object] = {"patient_id": f"SYN-{patient_idx:04d}"}
            record.update(row)
            record["diagnosis"] = diagnosis
            records.append(record)
            patient_idx += 1

    df = pd.DataFrame(records)
    # Перемешиваем строки детерминированно
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    return df


def ensure_dataset(
    output_path: Path | str = DEFAULT_DATASET_PATH,
    n_samples: int = 900,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Загружает существующий датасет или автоматически генерирует его при отсутствии.
    """
    path = Path(output_path)
    if path.exists():
        df = pd.read_csv(path, encoding="utf-8")
        expected_cols = set(SYMPTOM_IDS) | {"diagnosis"}
        if expected_cols.issubset(df.columns) and len(df) >= 600:
            return df
    return generate_synthetic_dataset(n_samples=n_samples, seed=seed, output_path=path)
