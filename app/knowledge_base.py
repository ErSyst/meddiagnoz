"""
Клиническая база знаний для дифференциальной диагностики неврозов и пограничных состояний
на основе классических руководств А.М. Свядоща («Неврозы») и А.В. Снежневского («Руководство по психиатрии»).
"""

from __future__ import annotations

from typing import Dict, List, Optional, TypedDict


class DiagnosisMeta(TypedDict):
    id: str
    name: str
    icd10: str
    short_name: str
    description: str
    clinical_guidance: str


class SymptomMeta(TypedDict):
    id: str
    name: str
    domain: str
    question: str
    description: str


class PresetMeta(TypedDict):
    id: str
    name: str
    description: str
    expected_diagnosis: str
    symptoms: Dict[str, Optional[int]]


DIAGNOSES: List[DiagnosisMeta] = [
    {
        "id": "neurasthenia",
        "name": "Неврастения",
        "icd10": "F48.0",
        "short_name": "Неврастения",
        "description": (
            "Астенический невроз, характеризующийся триадой «раздражительной слабости»: "
            "сочетанием повышенной возбудимости, быстрой психической и физической истощаемости, "
            "нарушениями сна и головной болью напряжения («каска неврастеника»)."
        ),
        "clinical_guidance": (
            "По А.М. Свядощу: ключевое значение имеет связь с длительным переутомлением "
            "или хроническим психоэмоциональным стрессом при сохранной критике к состоянию."
        ),
    },
    {
        "id": "hysteria",
        "name": "Истерический невроз",
        "icd10": "F44",
        "short_name": "Истерия",
        "description": (
            "Конверсионное (диссоциативное) расстройство с полиморфными функциональными "
            "неврологическими и соматическими симптомами, демонстративностью, повышенной "
            "внушаемостью и «условной желательностью» болезни."
        ),
        "clinical_guidance": (
            "По А.В. Снежневскому: функциональные парезы, афония и «ком в горле» не "
            "соответствуют анатомическим зонам иннервации и протекают при сохранных рефлексах."
        ),
    },
    {
        "id": "ocd",
        "name": "Невроз навязчивых состояний",
        "icd10": "F42",
        "short_name": "ОКР",
        "description": (
            "Обсессивно-компульсивный невроз с доминированием эгодистонных навязчивых мыслей, "
            "фобий и защитных ритуалов при выраженной внутренней борьбе и критическом отношении."
        ),
        "clinical_guidance": (
            "По А.М. Свядощу: пациент осознает чуждость и нелепость навязчивостей, "
            "активно пытается с ними бороться, однако невыполнение ритуала вызывает резкую тревогу."
        ),
    },
    {
        "id": "svd",
        "name": "Соматоформная вегетативная дисфункция (СВД)",
        "icd10": "F45.3",
        "short_name": "СВД (ВСД)",
        "description": (
            "Функциональный невроз с преобладанием полисистемных вегетативно-соматических "
            "расстройств (кардиалгии, тахикардия, лабильность АД, гипервентиляция, дискинезия ЖКТ, термоневроз)."
        ),
        "clinical_guidance": (
            "Диагноз требует исключения первичной соматической и органической патологии ЦНС; "
            "характерна фиксация на телесных ощущениях и вегетативных кризах."
        ),
    },
    {
        "id": "organic",
        "name": "Органическое поражение ЦНС",
        "icd10": "F06 / G93",
        "short_name": "Органика ЦНС",
        "description": (
            "Органическое заболевание головного мозга (сосудистого, травматического, "
            "инфекционно-токсического или нейродегенеративного генеза), имитирующее невроз "
            "на ранних или неврозоподобных стадиях."
        ),
        "clinical_guidance": (
            "Критически важный класс дифференциальной диагностики: наличие стойкого очагового "
            "дефицита, патологических рефлексов или изменений на МРТ/ЭЭГ исключает чистый невроз."
        ),
    },
    {
        "id": "norm",
        "name": "Норма",
        "icd10": "Z00.0",
        "short_name": "Норма",
        "description": (
            "Психическая норма или кратковременная физиологическая ситуативная реакция "
            "без клинически значимого невротического синдрома и органической симптоматики."
        ),
        "clinical_guidance": (
            "Отсутствуют устойчивые астенические, обсессивные, конверсионные и вегетативные "
            "синдромы, работоспособность и адаптация сохранены."
        ),
    },
]

DIAGNOSIS_NAMES: List[str] = [d["name"] for d in DIAGNOSES]
DIAGNOSIS_BY_NAME: Dict[str, DiagnosisMeta] = {d["name"]: d for d in DIAGNOSES}

DOMAINS: List[str] = [
    "Астено-эмоциональные",
    "Обсессивно-фобические",
    "Конверсионные и поведенческие",
    "Вегетативно-соматические",
    "Маркеры органической патологии ЦНС",
]

SYMPTOMS: List[SymptomMeta] = [
    # 1. Астено-эмоциональные (7)
    {
        "id": "irritable_weakness",
        "name": "Раздражительная слабость",
        "domain": "Астено-эмоциональные",
        "question": "Отмечаются ли вспышки раздражительности, за которыми быстро следует чувство бессилия и слезливость?",
        "description": "Сочетание повышенной эмоциональной возбудимости с быстрым нервным истощением — ключевой признак неврастении.",
    },
    {
        "id": "rapid_exhaustion",
        "name": "Быстрая истощаемость",
        "domain": "Астено-эмоциональные",
        "question": "Возникает ли выраженная физическая и умственная усталость даже при привычных нагрузках?",
        "description": "Прогрессирующее снижение выносливости, усталость уже в первой половине дня.",
    },
    {
        "id": "poor_concentration",
        "name": "Снижение концентрации внимания",
        "domain": "Астено-эмоциональные",
        "question": "Испытывает ли пациент трудности при сосредоточении, чтении, удержании нити разговора?",
        "description": "Вторичная рассеянность внимания на фоне астенизации без грубого интеллектуального дефекта.",
    },
    {
        "id": "emotional_lability",
        "name": "Эмоциональная лабильность",
        "domain": "Астено-эмоциональные",
        "question": "Наблюдаются ли резкие, нестойкие перепады настроения и повышенная слезливость?",
        "description": "Быстрая смена аффекта от незначительных внешних поводов.",
    },
    {
        "id": "elevated_anxiety",
        "name": "Повышенная тревожность",
        "domain": "Астено-эмоциональные",
        "question": "Присутствует ли постоянное внутреннее напряжение, предчувствие беды или беспокойство?",
        "description": "Стойкий фон психоэмоциональной напряженности.",
    },
    {
        "id": "critical_insight",
        "name": "Критическое отношение к болезни",
        "domain": "Астено-эмоциональные",
        "question": "Осознает ли пациент болезненный характер своего состояния и стремится ли к лечению?",
        "description": "Сохранная критика к симптомам (типична для неврозов и часто снижена при грубой органике и истерическом вытеснении).",
    },
    {
        "id": "psychogenic_trigger",
        "name": "Наличие психогенного триггера",
        "domain": "Астено-эмоциональные",
        "question": "Предшествовал ли дебюту заболевания острый или хронический психоэмоциональный конфликт/стресс?",
        "description": "Этиологическая связь симптоматики с психотравмирующей ситуацией (критерий К. Ясперса / А.М. Свядоща).",
    },
    # 2. Обсессивно-фобические (5)
    {
        "id": "obsessive_thoughts",
        "name": "Навязчивые мысли",
        "domain": "Обсессивно-фобические",
        "question": "Возникают ли непроизвольные тягостные мысли, сомнения или контрастные представления вопреки воле пациента?",
        "description": "Обсессии, воспринимаемые пациентом как чуждые и мучительные.",
    },
    {
        "id": "obsessive_rituals",
        "name": "Навязчивые ритуалы и действия",
        "domain": "Обсессивно-фобические",
        "question": "Выполняет ли пациент повторяющиеся защитные действия (мытье рук, перепроверки, счет)?",
        "description": "Компульсивные стереотипные действия, временно снижающие тревогу.",
    },
    {
        "id": "specific_phobias",
        "name": "Навязчивые страхи (фобии)",
        "domain": "Обсессивно-фобические",
        "question": "Имеются ли иррациональные страхи определенных ситуаций (кардиофобия, агорафобия, страх загрязнения)?",
        "description": "Стойкие фобические переживания с избегающим поведением.",
    },
    {
        "id": "internal_struggle",
        "name": "Внутренняя борьба с навязчивостями",
        "domain": "Обсессивно-фобические",
        "question": "Пытается ли пациент сознательно сопротивляться навязчивым мыслям и действиям?",
        "description": "Характерный признак невротического ОКР, отличающий его от бредовых расстройств.",
    },
    {
        "id": "magical_thinking",
        "name": "Тревожное ожидание несчастья без ритуала",
        "domain": "Обсессивно-фобические",
        "question": "Усиливается ли резко тревога при попытке отложить или не выполнить защитный ритуал?",
        "description": "Вторичная аффективная напряженность при блокировании компульсии.",
    },
    # 3. Конверсионные и поведенческие (7)
    {
        "id": "theatrical_behavior",
        "name": "Демонстративность поведения",
        "domain": "Конверсионные и поведенческие",
        "question": "Отмечаются ли театральность, яркость мимики, стремление привлечь внимание и драматизация жалоб?",
        "description": "Истероидный стиль предъявления жалоб и эмоциональная экспрессивность.",
    },
    {
        "id": "hand_eyelid_tremor",
        "name": "Тремор пальцев рук или век",
        "domain": "Конверсионные и поведенческие",
        "question": "Выявляется ли мелкоразмашистое дрожание сомкнутых век или пальцев вытянутых рук?",
        "description": "Функциональный невротический тремор, усиливающийся при эмоциональном напряжении.",
    },
    {
        "id": "motor_restlessness",
        "name": "Двигательное беспокойство",
        "domain": "Конверсионные и поведенческие",
        "question": "Наблюдается ли суетливость, нетерпеливость, постоянная смена позы во время беседы?",
        "description": "Психомоторное возбуждение на фоне тревоги или астенической раздражительности.",
    },
    {
        "id": "globus_hystericus",
        "name": "Ощущение «кома в горле»",
        "domain": "Конверсионные и поведенческие",
        "question": "Жалуется ли пациент на чувство спазма или «кома в горле» (globus hystericus) при волнении?",
        "description": "Классический конверсионный спазм глоточной мускулатуры без нарушения глотания твердой пищи.",
    },
    {
        "id": "functional_paresis_aphonia",
        "name": "Преходящие функциональные парезы / афония",
        "domain": "Конверсионные и поведенческие",
        "question": "Имеются ли эпизоды потери голоса (афонии), слабости в конечностях или шаткости при сохранных рефлексах?",
        "description": "Конверсионные двигательные/сенсорные выпадения, не укладывающиеся в зоны топической иннервации.",
    },
    {
        "id": "suggestibility",
        "name": "Повышенная внушаемость",
        "domain": "Конверсионные и поведенческие",
        "question": "Легко ли меняются или «мигрируют» жалобы пациента под влиянием расспроса врача и внешних факторов?",
        "description": "Высокая гипнабельность и чувствительность симптомов к психогенному внушению.",
    },
    {
        "id": "selective_amnesia",
        "name": "Избирательная (диссоциативная) амнезия",
        "domain": "Конверсионные и поведенческие",
        "question": "Наблюдается ли вытеснение из памяти только психотравмирующего события при сохранности остальной памяти?",
        "description": "Психогенная защитная амнезия при истерическом неврозе.",
    },
    # 4. Вегетативно-соматические (9)
    {
        "id": "neurasthenic_helmet",
        "name": "Головная боль («каска неврастеника»)",
        "domain": "Вегетативно-соматические",
        "question": "Беспокоит ли сжимающая головная боль по типу «обруча» или «каски», усиливающаяся к вечеру?",
        "description": "Характерная цефалгия мышечно-тонического напряжения при неврастении.",
    },
    {
        "id": "sleep_disturbance",
        "name": "Нарушения сна (инсомния)",
        "domain": "Вегетативно-соматические",
        "question": "Имеются ли трудности засыпания, частые ночные пробуждения или отсутствие чувства отдыха после сна?",
        "description": "Диссомнический синдром, усугубляющий дневную астению.",
    },
    {
        "id": "tachycardia_cardialgia",
        "name": "Тахикардия и кардиалгии",
        "domain": "Вегетативно-соматические",
        "question": "Беспокоят ли приступы сердцебиения, колющие или ноющие боли в области сердца при норме на ЭКГ?",
        "description": "Функциональные кардиоваскулярные проявления вегетативной дисфункции.",
    },
    {
        "id": "bp_lability",
        "name": "Лабильность артериального давления",
        "domain": "Вегетативно-соматические",
        "question": "Фиксируются ли нестойкие колебания АД на фоне стресса без поражения органов-мишеней?",
        "description": "Сосудистая дистония по гипер- или гипотоническому/смешанному типу.",
    },
    {
        "id": "hyperventilation",
        "name": "Гипервентиляционный синдром",
        "domain": "Вегетативно-соматические",
        "question": "Возникает ли ощущение нехватки воздуха, неудовлетворенности вдохом, частые глубокие вздохи?",
        "description": "Психогенная дыхательная дисфункция («тоскливый вздох»).",
    },
    {
        "id": "gi_dysfunction",
        "name": "Функциональные расстройства ЖКТ",
        "domain": "Вегетативно-соматические",
        "question": "Отмечаются ли тошнота, спазмы в животе, неустойчивый стул (СРК) при волнении и норме по ФГДС/УЗИ?",
        "description": "Вегетативная дисрегуляция моторики желудочно-кишечного тракта.",
    },
    {
        "id": "thermoneurosis",
        "name": "Термоневроз (субфебрилитет)",
        "domain": "Вегетативно-соматические",
        "question": "Наблюдается ли длительный субфебрилитет (37.0–37.4°C) без лабораторных признаков воспаления?",
        "description": "Нарушение центральной вегетативной терморегуляции, исчезающее во сне.",
    },
    {
        "id": "dizziness_syncope",
        "name": "Головокружение и липотимии",
        "domain": "Вегетативно-соматические",
        "question": "Возникают ли предобморочные состояния, потемнение в глазах или «туман в голове» в душных помещениях?",
        "description": "Вазовагальные и ортостатические вегетативные реакции.",
    },
    {
        "id": "hyperhidrosis_paresthesia",
        "name": "Гипергидроз и парестезии",
        "domain": "Вегетативно-соматические",
        "question": "Отмечаются ли повышенная потливость ладоней/стоп, похолодание кистей или ощущение «мурашек»?",
        "description": "Периферические симпато-адреналовые и парасимпатические маркеры.",
    },
    # 5. Маркеры органической патологии ЦНС (6)
    {
        "id": "focal_neurological_deficit",
        "name": "Стойкий очаговый неврологический дефицит",
        "domain": "Маркеры органической патологии ЦНС",
        "question": "Выявляются ли при осмотре стойкая асимметрия лица, нистагм, дизартрия или локальный парез?",
        "description": "Прямой топический признак структурного поражения головного мозга; исключает чистый невроз.",
    },
    {
        "id": "pathological_reflexes",
        "name": "Патологические рефлексы",
        "domain": "Маркеры органической патологии ЦНС",
        "question": "Определяются ли пирамидные знаки (Бабинского, Россолимо), рефлексы орального автоматизма или анизорефлексия?",
        "description": "Объективный неврологический маркер органического поражения проводящих путей ЦНС.",
    },
    {
        "id": "seizures_loss_consciousness",
        "name": "Судорожные припадки с потерей сознания",
        "domain": "Маркеры органической патологии ЦНС",
        "question": "Отмечались ли истинные судорожные приступы с утратой сознания, прикусом языка или постиктальным оглушением?",
        "description": "Эпилептиформный синдром органического генеза (отличать от истерического припадка).",
    },
    {
        "id": "severe_cognitive_decline",
        "name": "Выраженные когнитивные нарушения",
        "domain": "Маркеры органической патологии ЦНС",
        "question": "Имеются ли грубое снижение фиксационной памяти, дезориентировка или снижение критики/интеллекта?",
        "description": "Психоорганический синдром (триада Вальтер-Бюэля).",
    },
    {
        "id": "mri_eeg_organic_changes",
        "name": "Органические изменения на МРТ / ЭЭГ",
        "domain": "Маркеры органической патологии ЦНС",
        "question": "Зафиксированы ли по данным МРТ/КТ очаговые, атрофические изменения или очаговая/эпи-активность на ЭЭГ?",
        "description": "Инструментальное подтверждение структурно-органической патологии головного мозга.",
    },
    {
        "id": "no_psychogenic_trigger",
        "name": "Отсутствие психогенного триггера",
        "domain": "Маркеры органической патологии ЦНС",
        "question": "Развивается ли заболевание постепенно и автономно, без связи со стрессом и без отклика на отдых/психотерапию?",
        "description": "Прогредиентное эндогенно-органическое течение вопреки критериям психогении.",
    },
]

SYMPTOM_IDS: List[str] = [s["id"] for s in SYMPTOMS]
SYMPTOM_BY_ID: Dict[str, SymptomMeta] = {s["id"]: s for s in SYMPTOMS}
ORGANIC_SYMPTOM_IDS: List[str] = [
    s["id"] for s in SYMPTOMS if s["domain"] == "Маркеры органической патологии ЦНС"
]

# Клиническая матрица условных вероятностей проявления симптомов P(S_j = 1 | D_k)
# Откалибрована по клиническим описаниям А.М. Свядоща и А.В. Снежневского.
SYMPTOM_PROBABILITIES: Dict[str, Dict[str, float]] = {
    "Неврастения": {
        "irritable_weakness": 0.92,
        "rapid_exhaustion": 0.94,
        "poor_concentration": 0.86,
        "emotional_lability": 0.72,
        "elevated_anxiety": 0.65,
        "critical_insight": 0.94,
        "psychogenic_trigger": 0.88,
        "obsessive_thoughts": 0.08,
        "obsessive_rituals": 0.02,
        "specific_phobias": 0.10,
        "internal_struggle": 0.05,
        "magical_thinking": 0.01,
        "theatrical_behavior": 0.06,
        "hand_eyelid_tremor": 0.52,
        "motor_restlessness": 0.35,
        "globus_hystericus": 0.08,
        "functional_paresis_aphonia": 0.01,
        "suggestibility": 0.14,
        "selective_amnesia": 0.01,
        "neurasthenic_helmet": 0.84,
        "sleep_disturbance": 0.89,
        "tachycardia_cardialgia": 0.32,
        "bp_lability": 0.28,
        "hyperventilation": 0.22,
        "gi_dysfunction": 0.18,
        "thermoneurosis": 0.10,
        "dizziness_syncope": 0.24,
        "hyperhidrosis_paresthesia": 0.26,
        "focal_neurological_deficit": 0.0,
        "pathological_reflexes": 0.0,
        "seizures_loss_consciousness": 0.0,
        "severe_cognitive_decline": 0.02,
        "mri_eeg_organic_changes": 0.0,
        "no_psychogenic_trigger": 0.05,
    },
    "Истерический невроз": {
        "irritable_weakness": 0.34,
        "rapid_exhaustion": 0.38,
        "poor_concentration": 0.28,
        "emotional_lability": 0.88,
        "elevated_anxiety": 0.56,
        "critical_insight": 0.44,
        "psychogenic_trigger": 0.92,
        "obsessive_thoughts": 0.07,
        "obsessive_rituals": 0.02,
        "specific_phobias": 0.15,
        "internal_struggle": 0.05,
        "magical_thinking": 0.02,
        "theatrical_behavior": 0.93,
        "hand_eyelid_tremor": 0.45,
        "motor_restlessness": 0.58,
        "globus_hystericus": 0.84,
        "functional_paresis_aphonia": 0.78,
        "suggestibility": 0.91,
        "selective_amnesia": 0.62,
        "neurasthenic_helmet": 0.18,
        "sleep_disturbance": 0.48,
        "tachycardia_cardialgia": 0.35,
        "bp_lability": 0.26,
        "hyperventilation": 0.42,
        "gi_dysfunction": 0.22,
        "thermoneurosis": 0.12,
        "dizziness_syncope": 0.48,
        "hyperhidrosis_paresthesia": 0.34,
        "focal_neurological_deficit": 0.0,
        "pathological_reflexes": 0.0,
        "seizures_loss_consciousness": 0.02,
        "severe_cognitive_decline": 0.01,
        "mri_eeg_organic_changes": 0.0,
        "no_psychogenic_trigger": 0.04,
    },
    "Невроз навязчивых состояний": {
        "irritable_weakness": 0.32,
        "rapid_exhaustion": 0.45,
        "poor_concentration": 0.64,
        "emotional_lability": 0.36,
        "elevated_anxiety": 0.92,
        "critical_insight": 0.95,
        "psychogenic_trigger": 0.76,
        "obsessive_thoughts": 0.96,
        "obsessive_rituals": 0.89,
        "specific_phobias": 0.82,
        "internal_struggle": 0.91,
        "magical_thinking": 0.84,
        "theatrical_behavior": 0.05,
        "hand_eyelid_tremor": 0.22,
        "motor_restlessness": 0.44,
        "globus_hystericus": 0.10,
        "functional_paresis_aphonia": 0.01,
        "suggestibility": 0.12,
        "selective_amnesia": 0.01,
        "neurasthenic_helmet": 0.24,
        "sleep_disturbance": 0.68,
        "tachycardia_cardialgia": 0.28,
        "bp_lability": 0.20,
        "hyperventilation": 0.25,
        "gi_dysfunction": 0.14,
        "thermoneurosis": 0.06,
        "dizziness_syncope": 0.18,
        "hyperhidrosis_paresthesia": 0.32,
        "focal_neurological_deficit": 0.0,
        "pathological_reflexes": 0.0,
        "seizures_loss_consciousness": 0.0,
        "severe_cognitive_decline": 0.01,
        "mri_eeg_organic_changes": 0.0,
        "no_psychogenic_trigger": 0.08,
    },
    "Соматоформная вегетативная дисфункция (СВД)": {
        "irritable_weakness": 0.42,
        "rapid_exhaustion": 0.56,
        "poor_concentration": 0.40,
        "emotional_lability": 0.52,
        "elevated_anxiety": 0.78,
        "critical_insight": 0.82,
        "psychogenic_trigger": 0.80,
        "obsessive_thoughts": 0.10,
        "obsessive_rituals": 0.03,
        "specific_phobias": 0.28,
        "internal_struggle": 0.06,
        "magical_thinking": 0.02,
        "theatrical_behavior": 0.12,
        "hand_eyelid_tremor": 0.40,
        "motor_restlessness": 0.36,
        "globus_hystericus": 0.26,
        "functional_paresis_aphonia": 0.02,
        "suggestibility": 0.28,
        "selective_amnesia": 0.01,
        "neurasthenic_helmet": 0.36,
        "sleep_disturbance": 0.64,
        "tachycardia_cardialgia": 0.91,
        "bp_lability": 0.88,
        "hyperventilation": 0.85,
        "gi_dysfunction": 0.78,
        "thermoneurosis": 0.68,
        "dizziness_syncope": 0.79,
        "hyperhidrosis_paresthesia": 0.84,
        "focal_neurological_deficit": 0.0,
        "pathological_reflexes": 0.0,
        "seizures_loss_consciousness": 0.01,
        "severe_cognitive_decline": 0.01,
        "mri_eeg_organic_changes": 0.0,
        "no_psychogenic_trigger": 0.07,
    },
    "Органическое поражение ЦНС": {
        "irritable_weakness": 0.48,
        "rapid_exhaustion": 0.68,
        "poor_concentration": 0.82,
        "emotional_lability": 0.64,
        "elevated_anxiety": 0.35,
        "critical_insight": 0.26,
        "psychogenic_trigger": 0.08,
        "obsessive_thoughts": 0.08,
        "obsessive_rituals": 0.04,
        "specific_phobias": 0.08,
        "internal_struggle": 0.04,
        "magical_thinking": 0.02,
        "theatrical_behavior": 0.08,
        "hand_eyelid_tremor": 0.32,
        "motor_restlessness": 0.28,
        "globus_hystericus": 0.04,
        "functional_paresis_aphonia": 0.04,
        "suggestibility": 0.12,
        "selective_amnesia": 0.06,
        "neurasthenic_helmet": 0.24,
        "sleep_disturbance": 0.54,
        "tachycardia_cardialgia": 0.22,
        "bp_lability": 0.46,
        "hyperventilation": 0.14,
        "gi_dysfunction": 0.12,
        "thermoneurosis": 0.06,
        "dizziness_syncope": 0.56,
        "hyperhidrosis_paresthesia": 0.24,
        "focal_neurological_deficit": 0.88,
        "pathological_reflexes": 0.86,
        "seizures_loss_consciousness": 0.64,
        "severe_cognitive_decline": 0.82,
        "mri_eeg_organic_changes": 0.94,
        "no_psychogenic_trigger": 0.90,
    },
    "Норма": {
        "irritable_weakness": 0.04,
        "rapid_exhaustion": 0.08,
        "poor_concentration": 0.06,
        "emotional_lability": 0.06,
        "elevated_anxiety": 0.08,
        "critical_insight": 0.96,
        "psychogenic_trigger": 0.14,
        "obsessive_thoughts": 0.01,
        "obsessive_rituals": 0.0,
        "specific_phobias": 0.02,
        "internal_struggle": 0.0,
        "magical_thinking": 0.0,
        "theatrical_behavior": 0.02,
        "hand_eyelid_tremor": 0.02,
        "motor_restlessness": 0.04,
        "globus_hystericus": 0.01,
        "functional_paresis_aphonia": 0.0,
        "suggestibility": 0.05,
        "selective_amnesia": 0.0,
        "neurasthenic_helmet": 0.04,
        "sleep_disturbance": 0.08,
        "tachycardia_cardialgia": 0.04,
        "bp_lability": 0.04,
        "hyperventilation": 0.02,
        "gi_dysfunction": 0.04,
        "thermoneurosis": 0.01,
        "dizziness_syncope": 0.03,
        "hyperhidrosis_paresthesia": 0.04,
        "focal_neurological_deficit": 0.0,
        "pathological_reflexes": 0.0,
        "seizures_loss_consciousness": 0.0,
        "severe_cognitive_decline": 0.0,
        "mri_eeg_organic_changes": 0.0,
        "no_psychogenic_trigger": 0.10,
    },
}


def _build_preset(positive: List[str], missing: Optional[List[str]] = None) -> Dict[str, Optional[int]]:
    missing_set = set(missing or [])
    pos_set = set(positive)
    result: Dict[str, Optional[int]] = {}
    for sid in SYMPTOM_IDS:
        if sid in missing_set:
            result[sid] = None
        elif sid in pos_set:
            result[sid] = 1
        else:
            result[sid] = 0
    return result


CLINICAL_PRESETS: List[PresetMeta] = [
    {
        "id": "preset_neurasthenia",
        "name": "Неврастения",
        "description": "Классическая триада раздражительной слабости, утомляемости и «каски неврастеника» после хронического стресса.",
        "expected_diagnosis": "Неврастения",
        "symptoms": _build_preset(
            [
                "irritable_weakness",
                "rapid_exhaustion",
                "poor_concentration",
                "emotional_lability",
                "elevated_anxiety",
                "critical_insight",
                "psychogenic_trigger",
                "hand_eyelid_tremor",
                "neurasthenic_helmet",
                "sleep_disturbance",
                "tachycardia_cardialgia",
            ]
        ),
    },
    {
        "id": "preset_hysteria",
        "name": "Истерия",
        "description": "Конверсионная симптоматика после острого конфликта: демонстративность, «ком в горле», функциональная афония и внушаемость.",
        "expected_diagnosis": "Истерический невроз",
        "symptoms": _build_preset(
            [
                "emotional_lability",
                "elevated_anxiety",
                "psychogenic_trigger",
                "theatrical_behavior",
                "motor_restlessness",
                "globus_hystericus",
                "functional_paresis_aphonia",
                "suggestibility",
                "selective_amnesia",
                "dizziness_syncope",
                "hyperventilation",
            ]
        ),
    },
    {
        "id": "preset_ocd",
        "name": "ОКР",
        "description": "Навязчивые сомнения, защитные ритуалы, фобии, мучительная внутренняя борьба при полной критике.",
        "expected_diagnosis": "Невроз навязчивых состояний",
        "symptoms": _build_preset(
            [
                "poor_concentration",
                "elevated_anxiety",
                "critical_insight",
                "psychogenic_trigger",
                "obsessive_thoughts",
                "obsessive_rituals",
                "specific_phobias",
                "internal_struggle",
                "magical_thinking",
                "sleep_disturbance",
                "hyperhidrosis_paresthesia",
            ]
        ),
    },
    {
        "id": "preset_svd_missing",
        "name": "СВД с пропусками",
        "description": "Вегетативный профиль с 8 необследованными (пропущенными) симптомами для демонстрации восстановления ZETBraid.",
        "expected_diagnosis": "Соматоформная вегетативная дисфункция (СВД)",
        "symptoms": _build_preset(
            positive=[
                "rapid_exhaustion",
                "elevated_anxiety",
                "critical_insight",
                "psychogenic_trigger",
                "tachycardia_cardialgia",
                "bp_lability",
                "hyperventilation",
                "dizziness_syncope",
                "sleep_disturbance",
            ],
            missing=[
                "gi_dysfunction",
                "thermoneurosis",
                "hyperhidrosis_paresthesia",
                "hand_eyelid_tremor",
                "poor_concentration",
                "irritable_weakness",
                "neurasthenic_helmet",
                "mri_eeg_organic_changes",
            ],
        ),
    },
    {
        "id": "preset_organic",
        "name": "Органика",
        "description": "Профиль органического поражения ЦНС: очаговый дефицит, патологические рефлексы, изменения на МРТ/ЭЭГ без психогении.",
        "expected_diagnosis": "Органическое поражение ЦНС",
        "symptoms": _build_preset(
            [
                "rapid_exhaustion",
                "poor_concentration",
                "emotional_lability",
                "sleep_disturbance",
                "bp_lability",
                "dizziness_syncope",
                "focal_neurological_deficit",
                "pathological_reflexes",
                "seizures_loss_consciousness",
                "severe_cognitive_decline",
                "mri_eeg_organic_changes",
                "no_psychogenic_trigger",
            ]
        ),
    },
]
