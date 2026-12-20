"""
Продукционная медицинская экспертная система на базе experta
с поддержкой факторов уверенности Шортлиффа (CF in [-1, 1]),
интеграцией логико-тестовых правил Закревского–Журавлева и модулем трассировки вывода.
"""

from __future__ import annotations

import collections
import collections.abc

# Обязательный monkey-patch для совместимости experta с Python 3.10+
collections.Mapping = collections.abc.Mapping
collections.MutableMapping = collections.abc.MutableMapping
collections.Sequence = collections.abc.Sequence
collections.Iterable = collections.abc.Iterable
collections.Callable = collections.abc.Callable

from typing import Any, Dict, List, Optional

from experta import Fact, KnowledgeEngine, OR, Rule

from app.knowledge_base import (
    DIAGNOSIS_BY_NAME,
    DIAGNOSIS_NAMES,
    ORGANIC_SYMPTOM_IDS,
    SYMPTOM_BY_ID,
    SYMPTOM_IDS,
)


def combine_cf(cf1: float, cf2: float) -> float:
    """
    Классическая формула композиции факторов уверенности Э. Шортлиффа (MYCIN):
      - Оба >= 0: cf1 + cf2 * (1 - cf1)
      - Оба < 0:  cf1 + cf2 * (1 + cf1)
      - Разные знаки: (cf1 + cf2) / (1 - min(|cf1|, |cf2|))
    """
    cf1 = max(-1.0, min(1.0, float(cf1)))
    cf2 = max(-1.0, min(1.0, float(cf2)))
    if cf1 >= 0.0 and cf2 >= 0.0:
        res = cf1 + cf2 * (1.0 - cf1)
    elif cf1 < 0.0 and cf2 < 0.0:
        res = cf1 + cf2 * (1.0 + cf1)
    else:
        denom = 1.0 - min(abs(cf1), abs(cf2))
        if denom < 1e-9:
            res = 0.0
        else:
            res = (cf1 + cf2) / denom
    return round(max(-1.0, min(1.0, res)), 4)


class PatientSymptoms(Fact):
    """Факт рабочей памяти: полный профиль симптомов пациента (0/1)."""


class ABOVote(Fact):
    """Факт рабочей памяти: результат логико-тестовой оценки АВО (Закревский–Журавлев)."""


class NeurosisKnowledgeEngine(KnowledgeEngine):
    """
    Движок продукционных правил дифференциальной диагностики неврозов (experta).
    """

    def __init__(self, symptom_dict: Dict[str, int]) -> None:
        super().__init__()
        self.s: Dict[str, int] = dict(symptom_dict)
        self.cf_scores: Dict[str, float] = {d: 0.0 for d in DIAGNOSIS_NAMES}
        self.trace_logs: List[Dict[str, Any]] = []
        self.organic_notes: List[str] = []

    def _apply_cf(
        self,
        rule_id: str,
        title: str,
        target_diagnosis: str,
        delta_cf: float,
        matched_symptoms: List[str],
        rationale: str,
    ) -> None:
        prev_cf = self.cf_scores[target_diagnosis]
        new_cf = combine_cf(prev_cf, delta_cf)
        self.cf_scores[target_diagnosis] = new_cf
        self.trace_logs.append(
            {
                "rule_id": rule_id,
                "title": title,
                "target_diagnosis": target_diagnosis,
                "delta_cf": round(delta_cf, 3),
                "prev_cf": round(prev_cf, 3),
                "new_cf": round(new_cf, 3),
                "matched_symptoms": [
                    SYMPTOM_BY_ID[sid]["name"] if sid in SYMPTOM_BY_ID else sid
                    for sid in matched_symptoms
                ],
                "rationale": rationale,
            }
        )

    # =========================================================================
    # БЛОК 1. ПРАВИЛА ИСКЛЮЧЕНИЯ И ПОДТВЕРЖДЕНИЯ ОРГАНИЧЕСКОЙ ПАТОЛОГИИ ЦНС
    # =========================================================================

    @Rule(
        PatientSymptoms(mri_eeg_organic_changes=1),
        salience=100,
    )
    def rule_org_mri_eeg(self) -> None:
        self._apply_cf(
            "R-ORG-01",
            "Инструментальное подтверждение органики (МРТ/ЭЭГ)",
            "Органическое поражение ЦНС",
            0.78,
            ["mri_eeg_organic_changes"],
            "Выявленные структурные изменения на МРТ/КТ или очаговая/эпи-активность на ЭЭГ прямо указывают на органический субстрат.",
        )
        for neurosis in [
            "Неврастения",
            "Истерический невроз",
            "Невроз навязчивых состояний",
            "Соматоформная вегетативная дисфункция (СВД)",
            "Норма",
        ]:
            self.cf_scores[neurosis] = combine_cf(self.cf_scores[neurosis], -0.68)
        self.organic_notes.append(
            "Обнаружены инструментальные признаки поражения ЦНС (МРТ/ЭЭГ) — чистый психогенный невроз маловероятен."
        )

    @Rule(
        OR(
            PatientSymptoms(focal_neurological_deficit=1),
            PatientSymptoms(pathological_reflexes=1),
        ),
        salience=95,
    )
    def rule_org_neurology(self) -> None:
        matched = [
            k
            for k in ("focal_neurological_deficit", "pathological_reflexes")
            if self.s.get(k) == 1
        ]
        delta = 0.72 if len(matched) == 2 else 0.56
        self._apply_cf(
            "R-ORG-02",
            "Очаговая симптоматика и пирамидные знаки",
            "Органическое поражение ЦНС",
            delta,
            matched,
            "Стойкий очаговый дефицит и/или патологические рефлексы исключают чисто функциональный конверсионный или невротический генез.",
        )
        for neurosis in [
            "Неврастения",
            "Истерический невроз",
            "Невроз навязчивых состояний",
            "Соматоформная вегетативная дисфункция (СВД)",
            "Норма",
        ]:
            self.cf_scores[neurosis] = combine_cf(self.cf_scores[neurosis], -0.62)
        self.organic_notes.append(
            "Зафиксирован стойкий очаговый дефицит или патологические рефлексы, требующие ведения у невролога."
        )

    @Rule(
        OR(
            PatientSymptoms(seizures_loss_consciousness=1),
            PatientSymptoms(severe_cognitive_decline=1),
        ),
        salience=90,
    )
    def rule_org_cognitive_seizures(self) -> None:
        matched = [
            k
            for k in ("seizures_loss_consciousness", "severe_cognitive_decline")
            if self.s.get(k) == 1
        ]
        self._apply_cf(
            "R-ORG-03",
            "Психоорганический / эпилептиформный синдром",
            "Органическое поражение ЦНС",
            0.52 if len(matched) == 1 else 0.70,
            matched,
            "Истинные судорожные припадки с утратой сознания или выраженный когнитивный распад характерны для органического поражения ЦНС.",
        )
        self.cf_scores["Норма"] = combine_cf(self.cf_scores["Норма"], -0.75)

    @Rule(
        PatientSymptoms(
            no_psychogenic_trigger=1,
            psychogenic_trigger=0,
        ),
        salience=85,
    )
    def rule_org_no_psychogeny(self) -> None:
        self._apply_cf(
            "R-ORG-04",
            "Отсутствие психогенного триггера (критерий К. Ясперса)",
            "Органическое поражение ЦНС",
            0.34,
            ["no_psychogenic_trigger"],
            "Автономное прогредиентное течение без связи с психотравмой снижает вероятность реактивного невроза.",
        )

    @Rule(
        PatientSymptoms(
            focal_neurological_deficit=0,
            pathological_reflexes=0,
            mri_eeg_organic_changes=0,
            seizures_loss_consciousness=0,
            severe_cognitive_decline=0,
        ),
        salience=80,
    )
    def rule_org_exclusion(self) -> None:
        self._apply_cf(
            "R-ORG-00",
            "Исключение органической патологии ЦНС",
            "Органическое поражение ЦНС",
            -0.82,
            [],
            "Отсутствуют очаговый дефицит, патологические рефлексы, судорожные припадки, выраженный когнитивный дефицит и изменения на МРТ/ЭЭГ.",
        )
        self.organic_notes.append(
            "Органическая патология ЦНС надежно исключена: отсутствуют очаговые неврологические знаки, патологические рефлексы и инструментальные изменения МРТ/ЭЭГ."
        )

    # =========================================================================
    # БЛОК 2. НЕВРАСТЕНИЯ (АСТЕНИЧЕСКИЙ НЕВРОЗ)
    # =========================================================================

    @Rule(
        PatientSymptoms(irritable_weakness=1, rapid_exhaustion=1),
        salience=70,
    )
    def rule_neur_core(self) -> None:
        matched = ["irritable_weakness", "rapid_exhaustion"]
        if self.s.get("poor_concentration") == 1:
            matched.append("poor_concentration")
        delta = 0.62 if len(matched) == 3 else 0.50
        self._apply_cf(
            "R-NEUR-01",
            "Ядро астенического невроза (раздражительная слабость)",
            "Неврастения",
            delta,
            matched,
            "Классическое сочетание раздражительной слабости и быстрой истощаемости по А.М. Свядощу формирует основу неврастенического синдрома.",
        )

    @Rule(
        PatientSymptoms(neurasthenic_helmet=1, sleep_disturbance=1),
        salience=65,
    )
    def rule_neur_somatic(self) -> None:
        self._apply_cf(
            "R-NEUR-02",
            "Цефалгия напряжения («каска неврастеника») и инсомния",
            "Неврастения",
            0.44,
            ["neurasthenic_helmet", "sleep_disturbance"],
            "Сжимающая головная боль по типу «каски неврастеника» в сочетании с нарушением сна подтверждает астеническое истощение.",
        )

    @Rule(
        PatientSymptoms(
            critical_insight=1,
            psychogenic_trigger=1,
            irritable_weakness=1,
        ),
        salience=60,
    )
    def rule_neur_psychogenic(self) -> None:
        self._apply_cf(
            "R-NEUR-03",
            "Психогенная обусловленность при сохранной критике",
            "Неврастения",
            0.35,
            ["critical_insight", "psychogenic_trigger", "irritable_weakness"],
            "Сохранное критическое отношение к болезни и связь с переутомлением/стрессом подтверждают невротический характер астении.",
        )

    # =========================================================================
    # БЛОК 3. ИСТЕРИЧЕСКИЙ НЕВРОЗ (КОНВЕРСИОННОЕ РАССТРОЙСТВО)
    # =========================================================================

    @Rule(
        PatientSymptoms(theatrical_behavior=1, suggestibility=1),
        salience=70,
    )
    def rule_hyst_personality(self) -> None:
        matched = ["theatrical_behavior", "suggestibility"]
        if self.s.get("emotional_lability") == 1:
            matched.append("emotional_lability")
        self._apply_cf(
            "R-HYST-01",
            "Истероидный поведенческий паттерн и внушаемость",
            "Истерический невроз",
            0.56 if len(matched) == 3 else 0.46,
            matched,
            "Демонстративность поведения, яркость предъявления жалоб и повышенная внушаемость типичны для истерического невроза.",
        )

    @Rule(
        OR(
            PatientSymptoms(functional_paresis_aphonia=1),
            PatientSymptoms(globus_hystericus=1),
            PatientSymptoms(selective_amnesia=1),
        ),
        salience=68,
    )
    def rule_hyst_conversion(self) -> None:
        matched = [
            k
            for k in ("functional_paresis_aphonia", "globus_hystericus", "selective_amnesia")
            if self.s.get(k) == 1
        ]
        # Если рефлексы сохранены — это именно функциональная конверсия, а не органика
        reflexes_ok = self.s.get("pathological_reflexes", 0) == 0
        delta = min(0.76, 0.34 + 0.18 * len(matched)) if reflexes_ok else 0.15
        self._apply_cf(
            "R-HYST-02",
            "Конверсионные и диссоциативные симптомы",
            "Истерический невроз",
            delta,
            matched,
            "Наличие «кома в горле», функциональных парезов/афонии или диссоциативной амнезии при сохранных рефлексах указывает на конверсионный механизм.",
        )

    # =========================================================================
    # БЛОК 4. НЕВРОЗ НАВЯЗЧИВЫХ СОСТОЯНИЙ (ОКР)
    # =========================================================================

    @Rule(
        PatientSymptoms(obsessive_thoughts=1),
        OR(
            PatientSymptoms(obsessive_rituals=1),
            PatientSymptoms(specific_phobias=1),
        ),
        salience=72,
    )
    def rule_ocd_core(self) -> None:
        matched = ["obsessive_thoughts"]
        for k in ("obsessive_rituals", "specific_phobias"):
            if self.s.get(k) == 1:
                matched.append(k)
        delta = 0.72 if "obsessive_rituals" in matched else 0.56
        self._apply_cf(
            "R-OCD-01",
            "Обсессивно-компульсивная / фобическая триада",
            "Невроз навязчивых состояний",
            delta,
            matched,
            "Эгодистонные навязчивые мысли в сочетании с защитными ритуалами и/или фобиями формируют патогномоничное ядро ОКР.",
        )

    @Rule(
        PatientSymptoms(internal_struggle=1, critical_insight=1),
        salience=66,
    )
    def rule_ocd_struggle(self) -> None:
        matched = ["internal_struggle", "critical_insight"]
        if self.s.get("magical_thinking") == 1:
            matched.append("magical_thinking")
        if self.s.get("elevated_anxiety") == 1:
            matched.append("elevated_anxiety")
        self._apply_cf(
            "R-OCD-02",
            "Внутренняя борьба с навязчивостями и критика",
            "Невроз навязчивых состояний",
            0.52 if len(matched) >= 3 else 0.38,
            matched,
            "Активное сопротивление навязчивостям и осознание их чуждости подтверждают невротический уровень расстройства (по А.В. Снежневскому).",
        )

    # =========================================================================
    # БЛОК 5. СОМАТОФОРМНАЯ ВЕГЕТАТИВНАЯ ДИСФУНКЦИЯ (СВД)
    # =========================================================================

    @Rule(
        PatientSymptoms(tachycardia_cardialgia=1, bp_lability=1),
        salience=64,
    )
    def rule_svd_cardio(self) -> None:
        matched = ["tachycardia_cardialgia", "bp_lability"]
        if self.s.get("hyperventilation") == 1:
            matched.append("hyperventilation")
        self._apply_cf(
            "R-SVD-01",
            "Кардиоваскулярный и респираторный вегетативный кластер",
            "Соматоформная вегетативная дисфункция (СВД)",
            0.54 if len(matched) == 3 else 0.42,
            matched,
            "Сочетание функциональных кардиалгий, тахикардии и лабильности АД с гипервентиляцией характерно для СВД.",
        )

    @Rule(
        OR(
            PatientSymptoms(gi_dysfunction=1),
            PatientSymptoms(thermoneurosis=1),
            PatientSymptoms(hyperhidrosis_paresthesia=1),
            PatientSymptoms(dizziness_syncope=1),
        ),
        salience=60,
    )
    def rule_svd_polysystem(self) -> None:
        veg_ids = [
            "tachycardia_cardialgia",
            "bp_lability",
            "hyperventilation",
            "gi_dysfunction",
            "thermoneurosis",
            "dizziness_syncope",
            "hyperhidrosis_paresthesia",
        ]
        active_veg = [v for v in veg_ids if self.s.get(v) == 1]
        if len(active_veg) >= 3:
            # Снижаем вес СВД, если доминируют чистые ритуалы или грубая конверсия
            if self.s.get("obsessive_rituals") == 0 and self.s.get("functional_paresis_aphonia") == 0:
                delta = min(0.74, 0.25 + 0.08 * len(active_veg))
                self._apply_cf(
                    "R-SVD-02",
                    f"Полисистемная вегетативная дисрегуляция ({len(active_veg)} из 7 признаков)",
                    "Соматоформная вегетативная дисфункция (СВД)",
                    delta,
                    active_veg,
                    "Множественное вовлечение вегетативных систем (ССС, дыхание, ЖКТ, терморегуляция) при отсутствии конверсионных выпадений и компульсий.",
                )

    # =========================================================================
    # БЛОК 6. НОРМА (ОТСУТСТВИЕ КЛИНИЧЕСКИ ЗНАЧИМОЙ ПАТОЛОГИИ)
    # =========================================================================

    @Rule(
        PatientSymptoms(
            irritable_weakness=0,
            obsessive_thoughts=0,
            obsessive_rituals=0,
            theatrical_behavior=0,
            functional_paresis_aphonia=0,
            focal_neurological_deficit=0,
            pathological_reflexes=0,
            mri_eeg_organic_changes=0,
        ),
        salience=55,
    )
    def rule_norm_baseline(self) -> None:
        # Подсчитаем общую клиническую нагрузку (кроме critical_insight и psychogenic_trigger)
        clinical_burden = sum(
            self.s.get(sid, 0)
            for sid in SYMPTOM_IDS
            if sid not in ("critical_insight", "psychogenic_trigger")
        )
        if clinical_burden <= 2:
            self._apply_cf(
                "R-NORM-01",
                "Отсутствие осевых невротических и органических синдромов",
                "Норма",
                0.86 if clinical_burden == 0 else 0.72,
                [],
                f"Выявлено лишь {clinical_burden} неспецифических проявлений при полном отсутствии осевых симптомов неврозов и органики.",
            )
            for dx in [
                "Неврастения",
                "Истерический невроз",
                "Невроз навязчивых состояний",
                "Соматоформная вегетативная дисфункция (СВД)",
            ]:
                self.cf_scores[dx] = combine_cf(self.cf_scores[dx], -0.45)

    # =========================================================================
    # БЛОК 7. ПРАВИЛО ЛОГИКО-ТЕСТОВОГО МОДУЛЯ ЗАКРЕВСКОГО–ЖУРАВЛЕВА (АВО)
    # =========================================================================

    @Rule(ABOVote(), salience=40)
    def rule_zakrevsky_abo(self) -> None:
        abo_fact = None
        for f in self.facts.values():
            if isinstance(f, ABOVote):
                abo_fact = f
                break
        if abo_fact is None:
            return
        best_cls = abo_fact["best_class"]
        best_prob = float(abo_fact["best_prob"])
        matched_minimal = list(abo_fact["active_minimal_symptoms"])
        if best_prob >= 0.30:
            # Умеренный согласованный вклад логико-тестового голосования
            delta = min(0.42, max(0.16, (best_prob - 0.15) * 0.55))
            self._apply_cf(
                "R-TEST-ABO",
                "Логико-тестовое голосование АВО (Закревский–Журавлев)",
                best_cls,
                delta,
                matched_minimal[:6],
                f"По системе тупиковых тестов с весами Ю.И. Журавлева максимальная близость к эталонам класса «{best_cls}» (оценка {best_prob:.1%}).",
            )


class NeurosisExpertSystem:
    """
    Высокоуровневая обертка продукционной ЭС с трассировкой вывода и объяснением на русском языке.
    """

    def __init__(self, test_analyzer: Optional[Any] = None) -> None:
        self.test_analyzer = test_analyzer

    def evaluate(self, symptoms: Dict[str, int]) -> Dict[str, Any]:
        """
        Выполняет продукционный вывод по полному бинарному профилю симптомов.
        """
        clean_symptoms = {sid: int(bool(symptoms.get(sid, 0))) for sid in SYMPTOM_IDS}

        engine = NeurosisKnowledgeEngine(clean_symptoms)
        engine.reset()
        engine.declare(PatientSymptoms(**clean_symptoms))

        if self.test_analyzer is not None:
            import numpy as np

            vec = np.array([[clean_symptoms[sid] for sid in SYMPTOM_IDS]], dtype=int)
            probs = self.test_analyzer.predict_proba_abo(vec)[0]
            best_idx = int(probs.argmax())
            best_cls = self.test_analyzer.class_names[best_idx]
            best_prob = float(probs[best_idx])
            active_min = [
                fid
                for fid in self.test_analyzer.minimal_test_features
                if clean_symptoms.get(fid, 0) == 1
            ]
            engine.declare(
                ABOVote(
                    best_class=best_cls,
                    best_prob=best_prob,
                    active_minimal_symptoms=active_min,
                )
            )

        engine.run()

        # Определение ведущего диагноза по итоговому фактору уверенности CF
        sorted_cf = sorted(
            engine.cf_scores.items(), key=lambda kv: kv[1], reverse=True
        )
        best_diagnosis, best_cf = sorted_cf[0]

        # Защита: если все CF <= 0 (очень редкий пограничный случай), при отсутствии органики смотрим на АВО или Норму
        if best_cf <= 0.05 and self.test_analyzer is not None:
            # Мягкая калибровка при слабовыраженных симптомах
            clinical_burden = sum(
                clean_symptoms.get(sid, 0)
                for sid in SYMPTOM_IDS
                if sid not in ("critical_insight", "psychogenic_trigger")
            )
            if clinical_burden <= 2:
                best_diagnosis = "Норма"
                best_cf = max(best_cf, 0.55)
                engine.cf_scores["Норма"] = round(best_cf, 4)

        # Нормированная уверенность в [0, 1] для прогресс-бара (CF в [0, 1])
        confidence_pct = round(max(0.0, min(1.0, best_cf)), 4)

        # Подтверждающие симптомы для выбранного диагноза (сортируем по весу Журавлева)
        weights = (
            self.test_analyzer.zhuravlev_weights
            if self.test_analyzer is not None
            else {sid: 1.0 for sid in SYMPTOM_IDS}
        )
        present_symptoms = [
            {
                "id": sid,
                "name": SYMPTOM_BY_ID[sid]["name"],
                "domain": SYMPTOM_BY_ID[sid]["domain"],
                "weight": weights.get(sid, 0.5),
            }
            for sid in SYMPTOM_IDS
            if clean_symptoms.get(sid, 0) == 1
        ]
        present_symptoms.sort(key=lambda x: x["weight"], reverse=True)

        # Статус органических маркеров ЦНС
        present_organic = [
            SYMPTOM_BY_ID[sid]["name"]
            for sid in ORGANIC_SYMPTOM_IDS
            if clean_symptoms.get(sid, 0) == 1
        ]
        if not engine.organic_notes:
            if present_organic:
                organic_summary = (
                    "Обнаружены маркеры возможной органической патологии: "
                    + ", ".join(present_organic)
                    + ". Рекомендовано дообследование у невролога."
                )
            else:
                organic_summary = (
                    "Маркеры органического поражения ЦНС отсутствуют — картина соответствует функциональному расстройству."
                )
        else:
            organic_summary = " ".join(engine.organic_notes)

        explanation_text = self._build_russian_explanation(
            best_diagnosis=best_diagnosis,
            best_cf=best_cf,
            cf_scores=engine.cf_scores,
            trace_logs=engine.trace_logs,
            present_symptoms=present_symptoms,
            organic_summary=organic_summary,
        )

        return {
            "diagnosis": best_diagnosis,
            "icd10": DIAGNOSIS_BY_NAME[best_diagnosis]["icd10"],
            "cf": round(best_cf, 4),
            "confidence": confidence_pct,
            "cf_scores": {k: round(v, 4) for k, v in engine.cf_scores.items()},
            "fired_rules": engine.trace_logs,
            "key_symptoms": present_symptoms[:10],
            "organic_exclusion": {
                "is_organic_suspected": best_diagnosis == "Органическое поражение ЦНС"
                or len(present_organic) >= 2,
                "present_organic_markers": present_organic,
                "summary": organic_summary,
            },
            "explanation_text": explanation_text,
        }

    def _build_russian_explanation(
        self,
        best_diagnosis: str,
        best_cf: float,
        cf_scores: Dict[str, float],
        trace_logs: List[Dict[str, Any]],
        present_symptoms: List[Dict[str, Any]],
        organic_summary: str,
    ) -> str:
        lines: List[str] = []
        meta = DIAGNOSIS_BY_NAME[best_diagnosis]
        lines.append(
            f"ЗАКЛЮЧЕНИЕ ЭКСПЕРТНОЙ СИСТЕМЫ: {best_diagnosis} (МКБ-10: {meta['icd10']}), "
            f"фактор уверенности Шортлиффа CF = {best_cf:+.2f} ({max(0.0, best_cf)*100:.1f}%)."
        )
        lines.append("")
        lines.append("1. КЛИНИЧЕСКАЯ ИНТЕРПРЕТАЦИЯ:")
        lines.append(f"   {meta['description']}")
        lines.append(f"   {meta['clinical_guidance']}")
        lines.append("")
        lines.append("2. ДИФФЕРЕНЦИАЛЬНАЯ ДИАГНОСТИКА ОРГАНИЧЕСКОЙ ПАТОЛОГИИ ЦНС:")
        lines.append(f"   {organic_summary}")
        lines.append("")
        if present_symptoms:
            top_names = ", ".join(
                f"{s['name']} (вес {s['weight']:.2f})" for s in present_symptoms[:7]
            )
            lines.append("3. ВЕДУЩИЕ ЗАФИКСИРОВАННЫЕ СИМПТОМЫ:")
            lines.append(f"   {top_names}.")
            lines.append("")

        lines.append(f"4. ТРАССИРОВКА СРАБОТАВШИХ ПРОДУКЦИОННЫХ ПРАВИЛ ({len(trace_logs)}):")
        for idx, rule in enumerate(trace_logs, start=1):
            matched_str = (
                ", ".join(rule["matched_symptoms"])
                if rule["matched_symptoms"]
                else "отсутствие целевых маркеров"
            )
            lines.append(
                f"   [{idx}] {rule['rule_id']} «{rule['title']}» -> {rule['target_diagnosis']} "
                f"(ΔCF={rule['delta_cf']:+.2f}, итог CF={rule['new_cf']:+.2f}). "
                f"Триггеры: {matched_str}. Обоснование: {rule['rationale']}"
            )

        lines.append("")
        lines.append("5. ИТОГОВОЕ РАСПРЕДЕЛЕНИЕ ФАКТОРОВ УВЕРЕННОСТИ ПО КЛАССАМ:")
        for cls_name, score in sorted(cf_scores.items(), key=lambda kv: kv[1], reverse=True):
            lines.append(f"   • {cls_name}: CF = {score:+.3f}")

        return "\n".join(lines)
