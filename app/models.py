"""
SQLAlchemy ORM-модели для хранения истории медицинских консультаций.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from app.database import Base


class Consultation(Base):
    """Запись клинической консультации и результатов дифференциальной диагностики."""

    __tablename__ = "consultations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    patient_code = Column(String(64), nullable=False, index=True)
    raw_symptoms_json = Column(Text, nullable=False)
    imputed_symptoms_json = Column(Text, nullable=False)
    es_diagnosis = Column(String(128), nullable=False)
    es_confidence = Column(Float, nullable=False)
    nb_diagnosis = Column(String(128), nullable=False)
    svm_diagnosis = Column(String(128), nullable=False)
    explanation_text = Column(Text, nullable=False)
