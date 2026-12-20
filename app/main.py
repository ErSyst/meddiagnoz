"""
Главное приложение FastAPI для медицинской СППР диагностики неврозов.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.data_generator import ensure_dataset
from app.database import get_db, init_db
from app.knowledge_base import (
    CLINICAL_PRESETS,
    DIAGNOSES,
    DOMAINS,
    SYMPTOM_IDS,
    SYMPTOMS,
)
from app.ml_benchmark import MLBenchmarkSuite
from app.models import Consultation

STATIC_DIR = Path("static")
DIST_DIR = Path("dist")

benchmark_suite = MLBenchmarkSuite()


def initialize_system() -> None:
    """Инициализирует БД, датасет и обучает все модели (идемпотентно)."""
    init_db()
    if not benchmark_suite.is_ready:
        df = ensure_dataset()
        benchmark_suite.fit_and_benchmark(df)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_system()
    yield


app = FastAPI(
    title="Медицинская экспертная система диагностики неврозов",
    description="СППР на основе продукционных правил (experta), логико-тестового подхода Закревского–Журавлева и алгоритма ZETBraid.",
    version="1.0.0",
    lifespan=lifespan,
)

if (DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(DIST_DIR / "assets")), name="react-assets")

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class DiagnoseRequest(BaseModel):
    symptoms: Dict[str, Optional[int]] = Field(
        ...,
        description="Словарь {symptom_id: 1 | 0 | null}",
    )
    patient_code: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Обезличенный код пациента",
    )
    mode: Optional[str] = Field(
        default="full",
        description="Режим опроса: full или express",
    )


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    dist_index = DIST_DIR / "index.html"
    if dist_index.exists():
        return FileResponse(dist_index)
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Интерфейс не найден.")
    return FileResponse(index_path)


@app.get("/api/symptoms")
def get_symptoms() -> Dict[str, Any]:
    initialize_system()
    analyzer = benchmark_suite.test_analyzer
    minimal_set = set(analyzer.minimal_test_features)
    express_list = analyzer.express_test_features
    express_rank = {fid: idx + 1 for idx, fid in enumerate(express_list)}

    enriched_symptoms: List[Dict[str, Any]] = []
    for s in SYMPTOMS:
        sid = s["id"]
        enriched_symptoms.append(
            {
                **s,
                "zhuravlev_weight": analyzer.zhuravlev_weights.get(sid, 0.0),
                "in_minimal_test": sid in express_rank,
                "in_zakrevsky_core": sid in minimal_set,
                "minimal_test_rank": express_rank.get(sid),
            }
        )

    return {
        "domains": DOMAINS,
        "diagnoses": DIAGNOSES,
        "symptoms": enriched_symptoms,
        "minimal_test_count": len(express_list),
        "zakrevsky_core_count": len(minimal_set),
    }


@app.get("/api/presets")
def get_presets() -> Dict[str, Any]:
    return {"presets": CLINICAL_PRESETS}


@app.post("/api/diagnose")
def diagnose_patient(
    payload: DiagnoseRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    initialize_system()

    # Нормализуем входной словарь по всем 34 симптомам
    raw_symptoms: Dict[str, Optional[int]] = {}
    for sid in SYMPTOM_IDS:
        val = payload.symptoms.get(sid, None)
        if val is None:
            raw_symptoms[sid] = None
        else:
            raw_symptoms[sid] = 1 if int(val) == 1 else 0

    observed_count = sum(1 for v in raw_symptoms.values() if v is not None)
    if observed_count == 0:
        raise HTTPException(
            status_code=400,
            detail="Необходимо указать ответ хотя бы по одному клиническому признаку.",
        )

    # 1. Заполнение пропусков алгоритмом ZETBraid (если есть None)
    completed_symptoms, imputation_details = benchmark_suite.zet_imputer.impute_vector(
        raw_symptoms
    )

    # 2. Экспертная система (experta + CF + АВО Закревского/Журавлева)
    es_result = benchmark_suite.expert_system.evaluate(completed_symptoms)

    # 3. Модели сравнения (Naive Bayes & SVM RBF)
    ml_result = benchmark_suite.predict_ml_models(completed_symptoms)

    # 4. Сохранение консультации в SQLite
    patient_code = (payload.patient_code or "").strip()
    if not patient_code:
        stamp = datetime.now(timezone.utc).strftime("%H%M%S")
        patient_code = f"ПАЦ-{stamp}"

    consultation = Consultation(
        patient_code=patient_code,
        raw_symptoms_json=json.dumps(raw_symptoms, ensure_ascii=False),
        imputed_symptoms_json=json.dumps(
            {
                "completed_symptoms": completed_symptoms,
                "imputation_details": imputation_details,
            },
            ensure_ascii=False,
        ),
        es_diagnosis=es_result["diagnosis"],
        es_confidence=float(es_result["confidence"]),
        nb_diagnosis=ml_result["nb_diagnosis"],
        svm_diagnosis=ml_result["svm_diagnosis"],
        explanation_text=es_result["explanation_text"],
    )
    db.add(consultation)
    db.commit()
    db.refresh(consultation)

    return {
        "consultation_id": consultation.id,
        "created_at": consultation.created_at.isoformat(),
        "patient_code": consultation.patient_code,
        "mode": payload.mode or "full",
        "observed_count": observed_count,
        "missing_count": len(SYMPTOM_IDS) - observed_count,
        "raw_symptoms": raw_symptoms,
        "completed_symptoms": completed_symptoms,
        "imputation_details": imputation_details,
        "expert_system": es_result,
        "ml_comparison": ml_result,
    }


@app.get("/api/history")
def get_history(db: Session = Depends(get_db)) -> Dict[str, Any]:
    initialize_system()
    rows = (
        db.query(Consultation)
        .order_by(Consultation.created_at.desc(), Consultation.id.desc())
        .limit(50)
        .all()
    )

    items: List[Dict[str, Any]] = []
    for r in rows:
        raw_sym = json.loads(r.raw_symptoms_json)
        imp_payload = json.loads(r.imputed_symptoms_json)
        missing_count = sum(1 for v in raw_sym.values() if v is None)
        items.append(
            {
                "id": r.id,
                "created_at": r.created_at.isoformat(),
                "patient_code": r.patient_code,
                "es_diagnosis": r.es_diagnosis,
                "es_confidence": r.es_confidence,
                "nb_diagnosis": r.nb_diagnosis,
                "svm_diagnosis": r.svm_diagnosis,
                "missing_count": missing_count,
                "raw_symptoms": raw_sym,
                "completed_symptoms": imp_payload.get("completed_symptoms", {}),
                "imputation_details": imp_payload.get("imputation_details", []),
                "explanation_text": r.explanation_text,
            }
        )

    return {"consultations": items, "total": len(items)}


@app.get("/api/benchmark")
def get_benchmark() -> Dict[str, Any]:
    initialize_system()
    return benchmark_suite.benchmark_cache
