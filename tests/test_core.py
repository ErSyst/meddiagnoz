"""
Модульные и интеграционные тесты (pytest) для медицинской СППР диагностики неврозов.
"""

from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.data_generator import generate_synthetic_dataset
from app.expert_system import NeurosisExpertSystem, combine_cf
from app.knowledge_base import CLINICAL_PRESETS, DIAGNOSIS_NAMES, SYMPTOM_IDS
from app.main import app, initialize_system
from app.test_theory import TestTheoryAnalyzer
from app.zet_imputation import ZETBraidImputer


def test_dataset_generation(tmp_path):
    csv_path = tmp_path / "test_patients.csv"
    df = generate_synthetic_dataset(n_samples=660, seed=7, output_path=csv_path)
    assert csv_path.exists()
    assert len(df) == 660
    assert set(SYMPTOM_IDS).issubset(df.columns)
    assert set(df["diagnosis"].unique()) == set(DIAGNOSIS_NAMES)
    # Проверка бинарности симптомов
    vals = df[SYMPTOM_IDS].to_numpy()
    assert np.isin(vals, [0, 1]).all()


def test_zetbraid_imputation_with_none(tmp_path):
    csv_path = tmp_path / "zet_patients.csv"
    df = generate_synthetic_dataset(n_samples=600, seed=42, output_path=csv_path)
    X = df[SYMPTOM_IDS].to_numpy(dtype=int)

    imputer = ZETBraidImputer().fit(X)
    svd_preset = next(p for p in CLINICAL_PRESETS if p["id"] == "preset_svd_missing")
    missing_keys = [k for k, v in svd_preset["symptoms"].items() if v is None]
    assert len(missing_keys) >= 5

    completed, details = imputer.impute_vector(svd_preset["symptoms"])
    assert len(completed) == len(SYMPTOM_IDS)
    assert all(completed[sid] in (0, 1) for sid in SYMPTOM_IDS)
    assert len(details) == len(missing_keys)
    for item in details:
        assert item["imputed_value"] in (0, 1)
        assert 0.5 <= item["confidence"] <= 1.0


def test_zakrevsky_minimal_test_and_zhuravlev_weights(tmp_path):
    csv_path = tmp_path / "tt_patients.csv"
    df = generate_synthetic_dataset(n_samples=600, seed=42, output_path=csv_path)
    X = df[SYMPTOM_IDS].to_numpy(dtype=int)
    y = df["diagnosis"].to_numpy(dtype=object)

    analyzer = TestTheoryAnalyzer(minimal_test_target_size=14).fit(X, y)
    assert 5 <= len(analyzer.minimal_test_features) <= len(SYMPTOM_IDS)
    assert len(analyzer.express_test_features) == 14
    assert analyzer.separability_ratio >= 0.99
    assert len(analyzer.zhuravlev_weights) == len(SYMPTOM_IDS)
    assert all(0.0 < w <= 1.0 for w in analyzer.zhuravlev_weights.values())

    preds = analyzer.predict(X[:15])
    assert len(preds) == 15
    assert all(p in DIAGNOSIS_NAMES for p in preds)


def test_shortliffe_cf_and_expert_system_rules():
    # Формула композиции Шортлиффа
    assert combine_cf(0.6, 0.5) == pytest.approx(0.8, abs=1e-4)
    assert combine_cf(-0.5, -0.5) == pytest.approx(-0.75, abs=1e-4)

    es = NeurosisExpertSystem()

    # Проверка неврастении
    neur_preset = next(p for p in CLINICAL_PRESETS if p["id"] == "preset_neurasthenia")
    neur_vec = {k: int(v or 0) for k, v in neur_preset["symptoms"].items()}
    res_neur = es.evaluate(neur_vec)
    assert res_neur["diagnosis"] == "Неврастения"
    assert res_neur["cf"] > 0.7
    assert any(r["rule_id"] == "R-NEUR-01" for r in res_neur["fired_rules"])
    assert res_neur["organic_exclusion"]["is_organic_suspected"] is False

    # Проверка исключения невроза при органическом поражении ЦНС
    org_preset = next(p for p in CLINICAL_PRESETS if p["id"] == "preset_organic")
    org_vec = {k: int(v or 0) for k, v in org_preset["symptoms"].items()}
    res_org = es.evaluate(org_vec)
    assert res_org["diagnosis"] == "Органическое поражение ЦНС"
    assert res_org["organic_exclusion"]["is_organic_suspected"] is True
    assert any(r["rule_id"] == "R-ORG-01" for r in res_org["fired_rules"])


def test_fastapi_endpoints():
    initialize_system()
    with TestClient(app) as client:
        # 1. Главная страница
        r_root = client.get("/")
        assert r_root.status_code == 200
        assert "НевроДиагност" in r_root.text

        # 2. Справочник симптомов
        r_sym = client.get("/api/symptoms")
        assert r_sym.status_code == 200
        sym_json = r_sym.json()
        assert len(sym_json["symptoms"]) == len(SYMPTOM_IDS)
        assert sym_json["minimal_test_count"] == 14

        # 3. Пресеты
        r_presets = client.get("/api/presets")
        assert r_presets.status_code == 200
        presets = r_presets.json()["presets"]
        assert len(presets) >= 5

        # 4. Диагностика с пропусками (СВД)
        svd_preset = next(p for p in presets if p["id"] == "preset_svd_missing")
        r_diag = client.post(
            "/api/diagnose",
            json={
                "patient_code": "TEST-PYTEST-01",
                "mode": "full",
                "symptoms": svd_preset["symptoms"],
            },
        )
        assert r_diag.status_code == 200
        diag_json = r_diag.json()
        assert diag_json["expert_system"]["diagnosis"] == "Соматоформная вегетативная дисфункция (СВД)"
        assert len(diag_json["imputation_details"]) == 8
        assert diag_json["ml_comparison"]["nb_diagnosis"] in DIAGNOSIS_NAMES
        assert diag_json["ml_comparison"]["svm_diagnosis"] in DIAGNOSIS_NAMES

        # 5. История приемов в SQLite
        r_hist = client.get("/api/history")
        assert r_hist.status_code == 200
        hist_json = r_hist.json()
        assert any(c["patient_code"] == "TEST-PYTEST-01" for c in hist_json["consultations"])

        # 6. Бенчмарк
        r_bench = client.get("/api/benchmark")
        assert r_bench.status_code == 200
        bench_json = r_bench.json()
        assert len(bench_json["models"]) == 3
        assert len(bench_json["test_theory"]["top_features"]) == 15
