"""
临床信息点提取器
从SBAR交班记录中提取关键临床信息点（症状、体征、诊断、处置、注意事项）
"""

import re
import os
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any
from enum import Enum


class SignalType(Enum):
    """临床信息类型枚举"""
    SYMPTOM = "Symptom"           # 症状
    VITAL_SIGN = "VitalSign"      # 体征
    DIAGNOSIS = "Diagnosis"       # 诊断
    ACTION = "Action"             # 处置
    CAUTION = "Caution"          # 注意事项


# 字典加载器
def get_dictionaries_path() -> str:
    """获取字典目录路径"""
    return os.path.join(os.path.dirname(__file__), "dictionaries")


def load_dictionary_file(file_path: str) -> Dict[str, List[str]]:
    """
    加载字典文件。

    Args:
        file_path: 字典文件路径

    Returns:
        {分类: [关键词列表], ...}
    """
    result = {}
    if not os.path.exists(file_path):
        return result

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2:
                category = parts[0]
                keywords = [p for p in parts[1:] if p]
                if keywords:
                    result[category] = keywords
    return result


def load_symptom_dictionary() -> Dict[str, List[str]]:
    """加载症状字典"""
    path = os.path.join(get_dictionaries_path(), "symptoms.txt")
    return load_dictionary_file(path)


def load_vital_signs_dictionary() -> List[Dict[str, str]]:
    """加载生命体征字典"""
    path = os.path.join(get_dictionaries_path(), "vital_signs.txt")
    result = []
    if not os.path.exists(path):
        return result

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 3:
                result.append({
                    "type": parts[0],
                    "keywords": parts[1].split(";"),
                    "normal_range": parts[2],
                    "unit": parts[3] if len(parts) > 3 else "",
                    "critical_threshold": parts[4] if len(parts) > 4 else ""
                })
    return result


def load_diagnosis_dictionary() -> Dict[str, List[str]]:
    """加载诊断字典"""
    path = os.path.join(get_dictionaries_path(), "diagnoses.txt")
    return load_dictionary_file(path)


def load_action_dictionary() -> Dict[str, List[str]]:
    """加载处置字典"""
    path = os.path.join(get_dictionaries_path(), "actions.txt")
    return load_dictionary_file(path)


# 动态加载的字典（延迟加载）
_symptom_dict: Optional[Dict[str, List[str]]] = None
_diagnosis_dict: Optional[Dict[str, List[str]]] = None
_action_dict: Optional[Dict[str, List[str]]] = None


def get_symptom_keywords() -> Dict[str, List[str]]:
    """获取症状关键词字典（延迟加载）"""
    global _symptom_dict
    if _symptom_dict is None:
        _symptom_dict = load_symptom_dictionary()
    return _symptom_dict


def get_diagnosis_keywords() -> Dict[str, List[str]]:
    """获取诊断关键词字典（延迟加载）"""
    global _diagnosis_dict
    if _diagnosis_dict is None:
        _diagnosis_dict = load_diagnosis_dictionary()
    return _diagnosis_dict


def get_action_keywords() -> Dict[str, List[str]]:
    """获取处置关键词字典（延迟加载）"""
    global _action_dict
    if _action_dict is None:
        _action_dict = load_action_dictionary()
    return _action_dict


# 向后兼容：保留原有硬编码字典作为默认值
SYMPTOM_KEYWORDS = {
    "pain": ["疼痛", "痛", "头疼", "头痛", "胸痛", "腹痛", "腰痛", "背痛", "四肢痛", "骨痛", "关节痛"],
    "respiratory": ["呼吸困难", "气促", "气短", "喘息", "咳嗽", "咳痰", "咯血", "胸闷", "憋气"],
    "gastrointestinal": ["恶心", "呕吐", "呕血", "腹泻", "便秘", "腹胀", "腹痛", "消化不良", "食欲不振", "纳差"],
    "consciousness": ["意识障碍", "昏迷", "嗜睡", "谵妄", "精神恍惚", "神志不清", "晕厥", "头晕", "眩晕"],
    "bleeding": ["出血", "呕血", "咯血", "便血", "血尿", "阴道出血", "伤口渗血"],
    "fever": ["发热", "发烧", "高热", "低热", "体温升高"],
    "edema": ["水肿", "浮肿", "下肢水肿", "颜面水肿", "腹水", "胸水"],
    "skin": ["皮疹", "瘙痒", "红肿", "黄疸", "苍白", "发绀", "紫绀"],
}

DIAGNOSIS_KEYWORDS = {
    "cardiovascular": ["冠心病", "心绞痛", "心肌梗死", "心衰", "心力衰竭", "心律失常", "房颤", "室颤", "高血压", "低血压"],
    "respiratory": ["肺炎", "支气管炎", "慢阻肺", "COPD", "哮喘", "肺气肿", "胸腔积液", "气胸", "肺栓塞"],
    "gastrointestinal": ["胃炎", "胃溃疡", "十二指肠溃疡", "肠梗阻", "阑尾炎", "胆囊炎", "胰腺炎", "肝硬化"],
    "neurological": ["脑梗死", "脑出血", "脑卒中", "中风", "癫痫", "帕金森", "老年痴呆", "阿尔茨海默"],
    "endocrine": ["糖尿病", "甲亢", "甲减", "肾上腺功能不全"],
    "infection": ["感染", "败血症", "脓毒症", "菌血症"],
    "renal": ["肾功能不全", "肾衰竭", "尿毒症", "肾病综合征"],
}

ACTION_KEYWORDS = {
    "medication": ["用药", "给药", "服药", "静脉滴注", "静滴", "肌注", "口服", "皮下注射", "雾化吸入"],
    "examination": ["检查", "化验", "血常规", "尿常规", "心电图", "CT", "MRI", "B超", "超声", "X线", "胸片"],
    "treatment": ["手术", "换药", "引流", "插管", "导尿", "透析", "输血", "化疗", "放疗"],
    "nursing": ["翻身", "拍背", "吸痰", "口腔护理", "会阴护理", "导尿", "保留灌肠", "胃肠减压"],
    "monitoring": ["监测", "观察", "记录", "监护", "特级护理", "一级护理", "二级护理"],
}


@dataclass
class ClinicalSignal:
    """临床信息点数据类"""
    type: str           # 信号类型
    value: str         # 信号值
    section: str        # 来源SBAR字段
    confidence: float  # 置信度 0.0-1.0
    raw_match: str     # 原始匹配文本
    normalized: Optional[str] = None  # 标准化后的表述


# 生命体征正则模式
VITAL_SIGN_PATTERNS = {
    # 血压 (BP/Blood Pressure)
    "blood_pressure": [
        r"(?:BP|BP:|血压|血压：|blood pressure)[:\s]*(\d{2,3})/(\d{2,3})(?:\s*mmHg)?",
        r"(\d{2,3})/(\d{2,3})(?:\s*mmHg)?\s*(?:BP|血压)",
    ],
    # 体温 (Temperature)
    "temperature": [
        r"(?:T(?:emp(?:erature)?)?|体温|体温：)[:\s]*(\d{2}\.\d)(?:\s*℃|degrees?)?",
        r"(\d{2}\.\d)\s*℃",
    ],
    # 心率 (Heart Rate / Pulse)
    "heart_rate": [
        r"(?:HR|心率|心率：|脉搏|pulse)[:\s]*(\d{2,3})(?:\s*(?:bpm|次/分|次\/分))?",
        r"(\d{2,3})\s*(?:bpm|次/分|次\/分)",
    ],
    # 呼吸频率 (Respiratory Rate)
    "respiratory_rate": [
        r"(?:RR|呼吸|呼吸：|呼吸频率)[:\s]*(\d{2})(?:\s*(?:次/分|次\/分|/min))?",
        r"(\d{2})\s*(?:次/分|次\/分|/min)",
    ],
    # 血氧饱和度 (SpO2)
    "spo2": [
        r"(?:SpO2|血氧|血氧饱和度|血氧：)[:\s]*(\d{2,3})(?:\s*%)?",
        r"(\d{2,3})%\s*(?:SpO2|血氧)",
    ],
    # 血糖 (Blood Glucose)
    "blood_glucose": [
        r"(?:血糖|BG|Blood glucose)[:\s]*(\d{2,3})(?:\s*mg\/dL)?",
    ],
}

# 症状关键词字典（按严重程度分类）
SYMPTOM_KEYWORDS = {
    # 疼痛类
    "pain": ["疼痛", "痛", "头疼", "头痛", "胸痛", "腹痛", "腰痛", "背痛", "四肢痛", "骨痛", "关节痛"],
    # 呼吸类
    "respiratory": ["呼吸困难", "气促", "气短", "喘息", "咳嗽", "咳痰", "咯血", "胸闷", "憋气"],
    # 消化类
    "gastrointestinal": ["恶心", "呕吐", "呕血", "腹泻", "便秘", "腹胀", "腹痛", "消化不良", "食欲不振", "纳差"],
    # 意识类
    "consciousness": ["意识障碍", "昏迷", "嗜睡", "谵妄", "精神恍惚", "神志不清", "晕厥", "头晕", "眩晕"],
    # 出血类
    "bleeding": ["出血", "呕血", "咯血", "便血", "血尿", "阴道出血", "伤口渗血"],
    # 发热类
    "fever": ["发热", "发烧", "高热", "低热", "体温升高"],
    # 水肿类
    "edema": ["水肿", "浮肿", "下肢水肿", "颜面水肿", "腹水", "胸水"],
    # 皮疹类
    "skin": ["皮疹", "瘙痒", "红肿", "黄疸", "苍白", "发绀", "紫绀"],
}

# 诊断关键词字典
DIAGNOSIS_KEYWORDS = {
    # 心血管
    "cardiovascular": ["冠心病", "心绞痛", "心肌梗死", "心衰", "心力衰竭", "心律失常", "房颤", "室颤", "高血压", "低血压"],
    # 呼吸
    "respiratory": ["肺炎", "支气管炎", "慢阻肺", "COPD", "哮喘", "肺气肿", "胸腔积液", "气胸", "肺栓塞"],
    # 消化
    "gastrointestinal": ["胃炎", "胃溃疡", "十二指肠溃疡", "肠梗阻", "阑尾炎", "胆囊炎", "胰腺炎", "肝硬化"],
    # 神经系统
    "neurological": ["脑梗死", "脑出血", "脑卒中", "中风", "癫痫", "帕金森", "老年痴呆", "阿尔茨海默"],
    # 内分泌
    "endocrine": ["糖尿病", "甲亢", "甲减", "肾上腺功能不全"],
    # 感染
    "infection": ["感染", "败血症", "脓毒症", "菌血症"],
    # 肾功能
    "renal": ["肾功能不全", "肾衰竭", "尿毒症", "肾病综合征"],
}

# 处置/动作关键词
ACTION_KEYWORDS = {
    # 用药类
    "medication": ["用药", "给药", "服药", "静脉滴注", "静滴", "肌注", "口服", "皮下注射", "雾化吸入"],
    # 检查类
    "examination": ["检查", "化验", "血常规", "尿常规", "心电图", "CT", "MRI", "B超", "超声", "X线", "胸片"],
    # 治疗类
    "treatment": ["手术", "换药", "引流", "插管", "导尿", "透析", "输血", "化疗", "放疗"],
    # 护理类
    "nursing": ["翻身", "拍背", "吸痰", "口腔护理", "会阴护理", "导尿", "保留灌肠", "胃肠减压"],
    # 监测类
    "monitoring": ["监测", "观察", "记录", "监护", "特级护理", "一级护理", "二级护理"],
}

# 注意事项关键词
CAUTION_KEYWORDS = {
    # 过敏
    "allergy": ["过敏", "过敏史", "过敏体质", "药物过敏", "食物过敏"],
    # 坠床跌倒
    "fall_risk": ["坠床", "跌倒", "跌倒风险", "防跌倒", "防坠床"],
    # 压疮
    "pressure_injury": ["压疮", "压疮风险", "防压疮", "皮肤破损"],
    # 管道
    "tube": ["管道", "引流管", "胃管", "尿管", "深静脉置管", "气管插管", "管道滑脱"],
    # 禁食
    "fasting": ["禁食", "禁水", "术前禁食", "鼻饲"],
    # 隔离
    "isolation": ["隔离", "床边隔离", "接触隔离", "空气隔离"],
}


def extract_vital_signals(sbar_section: str, section_name: str) -> List[ClinicalSignal]:
    """
    从SBAR字段中提取生命体征信息。

    Args:
        sbar_section: SBAR字段文本内容
        section_name: 字段名称 (situation/background/assessment/recommendation)

    Returns:
        生命体征信息点列表
    """
    signals = []
    if not sbar_section:
        return signals

    text = str(sbar_section)

    # 提取血压
    for pattern in VITAL_SIGN_PATTERNS["blood_pressure"]:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            systolic, diastolic = match.group(1), match.group(2)
            raw = match.group(0)
            signals.append(ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value=f"血压{systolic}/{diastolic}mmHg",
                section=section_name,
                confidence=0.95,
                raw_match=raw,
                normalized=f"BP:{systolic}/{diastolic}"
            ))
            break  # 每种模式只匹配一次

    # 提取体温
    for pattern in VITAL_SIGN_PATTERNS["temperature"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            temp = match.group(1)
            raw = match.group(0)
            # 判断是否发热
            temp_val = float(temp)
            if temp_val >= 37.5:
                severity = "发热"
            elif temp_val >= 36.0:
                severity = "正常"
            else:
                severity = "体温偏低"
            signals.append(ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value=f"体温{temp}℃({severity})",
                section=section_name,
                confidence=0.95,
                raw_match=raw,
                normalized=f"T:{temp}°C"
            ))
            break

    # 提取心率
    for pattern in VITAL_SIGN_PATTERNS["heart_rate"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            hr = match.group(1)
            raw = match.group(0)
            hr_val = int(hr)
            if hr_val > 100:
                severity = "心动过速"
            elif hr_val < 60:
                severity = "心动过缓"
            else:
                severity = "正常"
            signals.append(ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value=f"心率{hr}次/分({severity})",
                section=section_name,
                confidence=0.95,
                raw_match=raw,
                normalized=f"HR:{hr}bpm"
            ))
            break

    # 提取呼吸频率
    for pattern in VITAL_SIGN_PATTERNS["respiratory_rate"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            rr = match.group(1)
            raw = match.group(0)
            rr_val = int(rr)
            if rr_val > 20:
                severity = "呼吸急促"
            elif rr_val < 12:
                severity = "呼吸过缓"
            else:
                severity = "正常"
            signals.append(ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value=f"呼吸{rr}次/分({severity})",
                section=section_name,
                confidence=0.90,
                raw_match=raw,
                normalized=f"RR:{rr}/min"
            ))
            break

    # 提取血氧饱和度
    for pattern in VITAL_SIGN_PATTERNS["spo2"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            spo2 = match.group(1)
            raw = match.group(0)
            spo2_val = int(spo2)
            if spo2_val < 90:
                severity = "低氧血症"
            elif spo2_val < 95:
                severity = "偏低"
            else:
                severity = "正常"
            signals.append(ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value=f"SpO2{spo2}%({severity})",
                section=section_name,
                confidence=0.95,
                raw_match=raw,
                normalized=f"SpO2:{spo2}%"
            ))
            break

    # 提取血糖
    for pattern in VITAL_SIGN_PATTERNS["blood_glucose"]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            bg = match.group(1)
            raw = match.group(0)
            signals.append(ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value=f"血糖{bg}mg/dL",
                section=section_name,
                confidence=0.90,
                raw_match=raw,
                normalized=f"BG:{bg}mg/dL"
            ))
            break

    return signals


def extract_symptom_signals(sbar_section: str, section_name: str) -> List[ClinicalSignal]:
    """
    从SBAR字段中提取症状信息。

    Args:
        sbar_section: SBAR字段文本内容
        section_name: 字段名称

    Returns:
        症状信息点列表
    """
    signals = []
    if not sbar_section:
        return signals

    text = str(sbar_section)

    # 优先使用外部字典，否则使用内置字典
    symptom_keywords = get_symptom_keywords() if os.path.exists(os.path.join(get_dictionaries_path(), "symptoms.txt")) else SYMPTOM_KEYWORDS

    for category, keywords in symptom_keywords.items():
        for keyword in keywords:
            if keyword in text:
                # 计算上下文置信度
                idx = text.index(keyword)
                context_start = max(0, idx - 10)
                context_end = min(len(text), idx + len(keyword) + 10)
                context = text[context_start:context_end]

                # 判断是否有严重程度修饰词
                severity_modifier = ""
                if any(w in context for w in ["严重", "剧烈", "明显", "显著"]):
                    severity_modifier = "严重"
                elif any(w in context for w in ["轻微", "轻度", "少许", "略有"]):
                    severity_modifier = "轻微"

                signals.append(ClinicalSignal(
                    type=SignalType.SYMPTOM.value,
                    value=f"{severity_modifier}{keyword}" if severity_modifier else keyword,
                    section=section_name,
                    confidence=0.85,
                    raw_match=keyword,
                    normalized=keyword
                ))

    # 去重（同一症状只在最早匹配时添加）
    seen = set()
    unique_signals = []
    for sig in signals:
        if sig.normalized not in seen:
            seen.add(sig.normalized)
            unique_signals.append(sig)

    return unique_signals


def extract_diagnosis_signals(sbar_section: str, section_name: str) -> List[ClinicalSignal]:
    """
    从SBAR字段中提取诊断信息。

    Args:
        sbar_section: SBAR字段文本内容
        section_name: 字段名称

    Returns:
        诊断信息点列表
    """
    signals = []
    if not sbar_section:
        return signals

    text = str(sbar_section)

    # 优先使用外部字典，否则使用内置字典
    diagnosis_keywords = get_diagnosis_keywords() if os.path.exists(os.path.join(get_dictionaries_path(), "diagnoses.txt")) else DIAGNOSIS_KEYWORDS

    for category, keywords in diagnosis_keywords.items():
        for keyword in keywords:
            if keyword in text:
                signals.append(ClinicalSignal(
                    type=SignalType.DIAGNOSIS.value,
                    value=keyword,
                    section=section_name,
                    confidence=0.90,
                    raw_match=keyword,
                    normalized=keyword
                ))

    # 去重
    seen = set()
    unique_signals = []
    for sig in signals:
        if sig.normalized not in seen:
            seen.add(sig.normalized)
            unique_signals.append(sig)

    return unique_signals


def extract_action_signals(sbar_section: str, section_name: str) -> List[ClinicalSignal]:
    """
    从SBAR字段中提取处置/动作信息。

    Args:
        sbar_section: SBAR字段文本内容
        section_name: 字段名称

    Returns:
        处置信息点列表
    """
    signals = []
    if not sbar_section:
        return signals

    text = str(sbar_section)

    # 优先使用外部字典，否则使用内置字典
    action_keywords = get_action_keywords() if os.path.exists(os.path.join(get_dictionaries_path(), "actions.txt")) else ACTION_KEYWORDS

    for category, keywords in action_keywords.items():
        for keyword in keywords:
            if keyword in text:
                # 检查是否有否定词（未执行）
                idx = text.index(keyword)
                context_start = max(0, idx - 6)
                context_end = min(len(text), idx + len(keyword) + 6)
                context = text[context_start:context_end]

                if any(w in context for w in ["未", "未执行", "未做", "暂未"]):
                    confidence = 0.5  # 降低置信度因为是"未执行"
                else:
                    confidence = 0.85

                signals.append(ClinicalSignal(
                    type=SignalType.ACTION.value,
                    value=keyword,
                    section=section_name,
                    confidence=confidence,
                    raw_match=keyword,
                    normalized=keyword
                ))

    # 去重
    seen = set()
    unique_signals = []
    for sig in signals:
        if sig.normalized not in seen:
            seen.add(sig.normalized)
            unique_signals.append(sig)

    return unique_signals


def extract_caution_signals(sbar_section: str, section_name: str) -> List[ClinicalSignal]:
    """
    从SBAR字段中提取注意事项/风险提示信息。

    Args:
        sbar_section: SBAR字段文本内容
        section_name: 字段名称

    Returns:
        注意事项信息点列表
    """
    signals = []
    if not sbar_section:
        return signals

    text = str(sbar_section)

    for category, keywords in CAUTION_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                signals.append(ClinicalSignal(
                    type=SignalType.CAUTION.value,
                    value=keyword,
                    section=section_name,
                    confidence=0.95,
                    raw_match=keyword,
                    normalized=keyword
                ))

    # 去重
    seen = set()
    unique_signals = []
    for sig in signals:
        if sig.normalized not in seen:
            seen.add(sig.normalized)
            unique_signals.append(sig)

    return unique_signals


def extract_signals(sbar_record: Dict[str, Any]) -> List[ClinicalSignal]:
    """
    从SBAR交班记录中提取所有类型的临床信息点。

    Args:
        sbar_record: SBAR解析后的记录字典，包含situation/background/assessment/recommendation字段

    Returns:
        信息点列表 [{type, value, section, confidence, raw_match, normalized}, ...]
    """
    all_signals = []

    # 获取SBAR各字段
    sections = {
        "situation": sbar_record.get("situation"),
        "background": sbar_record.get("background"),
        "assessment": sbar_record.get("assessment"),
        "recommendation": sbar_record.get("recommendation"),
    }

    # 从各字段提取各类信息
    for section_name, section_text in sections.items():
        if not section_text:
            continue

        # 提取各类信号
        all_signals.extend(extract_vital_signals(section_text, section_name))
        all_signals.extend(extract_symptom_signals(section_text, section_name))
        all_signals.extend(extract_diagnosis_signals(section_text, section_name))
        all_signals.extend(extract_action_signals(section_text, section_name))
        all_signals.extend(extract_caution_signals(section_text, section_name))

    return all_signals


def signals_to_dict(signals: List[ClinicalSignal]) -> List[Dict[str, Any]]:
    """将ClinicalSignal列表转换为字典列表（便于JSON序列化）"""
    return [asdict(s) for s in signals]


class SignalExtractor:
    """临床信息点提取器类，支持批量提取和统计"""

    def __init__(self):
        self.stats = {
            "total_signals": 0,
            "by_type": {t.value: 0 for t in SignalType},
            "by_section": {"situation": 0, "background": 0, "assessment": 0, "recommendation": 0}
        }

    def extract(self, sbar_record: Dict[str, Any]) -> List[ClinicalSignal]:
        """提取单条记录的信息点"""
        signals = extract_signals(sbar_record)

        # 更新统计
        self.stats["total_signals"] += len(signals)
        for sig in signals:
            self.stats["by_type"][sig.type] += 1
            if sig.section in self.stats["by_section"]:
                self.stats["by_section"][sig.section] += 1

        return signals

    def extract_batch(self, sbar_records: List[Dict[str, Any]]) -> List[List[ClinicalSignal]]:
        """批量提取信息点"""
        return [self.extract(record) for record in sbar_records]

    def get_stats(self) -> Dict[str, Any]:
        """获取提取统计信息"""
        return self.stats.copy()
