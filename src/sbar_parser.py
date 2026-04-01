"""
SBAR文本解析器
解析SBAR护理交班记录，提取Situation/Background/Assessment/Recommendation四个字段
"""

import re
import math
from typing import Dict, List, Optional, Any


def _is_null_or_nan(v) -> bool:
    """检查值是否为空、None或NaN"""
    if v is None:
        return True
    try:
        if isinstance(v, float) and math.isnan(v):
            return True
    except (TypeError, ValueError):
        pass
    if isinstance(v, str) and not v.strip():
        return True
    return False


def parse_sbar_record(record: Dict[str, Any]) -> Dict[str, Optional[str]]:
    """
    解析单条SBAR交班记录。

    支持两种输入模式：
    1. 结构化字段输入：record已经包含situation/background/assessment/recommendation键
    2. 自由文本输入：需要从raw_text中自动分割

    Args:
        record: 包含SBAR字段的字典，或包含raw_text的自由文本

    Returns:
        包含解析后SBAR四字段的字典
        {
            "situation": str,
            "background": str,
            "assessment": str,
            "recommendation": str,
            "parsing_mode": "structured" | "free_text",
            "is_complete": bool,
            "missing_fields": List[str]
        }
    """
    result = {
        "situation": None,
        "background": None,
        "assessment": None,
        "recommendation": None,
        "parsing_mode": None,
        "is_complete": False,
        "missing_fields": []
    }

    # 优先检查结构化字段（支持大小写不敏感）
    sbar_keys_lower = ["situation", "background", "assessment", "recommendation"]
    # 建立大小写不敏感的字段映射
    record_lower = {k.lower(): v for k, v in record.items()}
    structured = {k: record_lower.get(k) for k in sbar_keys_lower}

    if all(not _is_null_or_nan(v) and str(v).strip() for v in structured.values()):
        result.update({
            "situation": str(structured["situation"]).strip(),
            "background": str(structured["background"]).strip(),
            "assessment": str(structured["assessment"]).strip(),
            "recommendation": str(structured["recommendation"]).strip(),
            "parsing_mode": "structured",
            "is_complete": True,
            "missing_fields": []
        })
        return result

    # 检查raw_text自由文本模式
    raw_text = record.get("raw_text") or record.get("text") or record.get("content")
    if raw_text:
        parsed = parse_sbar_text(raw_text)
        result.update(parsed)
        result["parsing_mode"] = "free_text"
        return result

    # 字段缺失检测
    missing = [k for k in sbar_keys_lower if _is_null_or_nan(record_lower.get(k)) or not str(record_lower.get(k)).strip()]
    result["missing_fields"] = missing

    # 返回已有的有效字段
    for k in sbar_keys_lower:
        v = record_lower.get(k)
        if not _is_null_or_nan(v) and str(v).strip():
            result[k] = str(v).strip()

    return result


def parse_sbar_text(raw_text: str) -> Dict[str, Any]:
    """
    从自由文本中自动分割SBAR四字段。

    SBAR分割策略：
    1. 尝试使用标准标记：S:/Situation:、Background:、A:/Assessment:、R:/Recommendation:
    2. 尝试使用中文标记：情况、背景、评估、建议
    3. 尝试智能段落分割（按句子长度和关键词）

    Args:
        raw_text: 原始SBAR文本

    Returns:
        包含SBAR四字段及元数据的字典
    """
    if not raw_text or not str(raw_text).strip():
        return {
            "situation": None,
            "background": None,
            "assessment": None,
            "recommendation": None,
            "is_complete": False,
            "missing_fields": ["situation", "background", "assessment", "recommendation"],
            "parsing_confidence": 0.0
        }

    text = str(raw_text).strip()
    result = {
        "situation": None,
        "background": None,
        "assessment": None,
        "recommendation": None,
        "is_complete": False,
        "missing_fields": [],
        "parsing_confidence": 0.0
    }

    # 策略1: 标准英文标记
    en_patterns = [
        (r"(?:^|\n)S(?:ituation)?[:\s]+(.+?)(?=\n(?:B(?:ackground)?|A(?:ssessment)?|R(?:ecommendation)?)[:\s]|$)", "situation"),
        (r"(?:^|\n)B(?:ackground)?[:\s]+(.+?)(?=\n(?:A(?:ssessment)?|R(?:ecommendation)?)[:\s]|$)", "background"),
        (r"(?:^|\n)A(?:ssessment)?[:\s]+(.+?)(?=\n(?:R(?:ecommendation)?)[:\s]|$)", "assessment"),
        (r"(?:^|\n)R(?:ecommendation)?[:\s]+(.+?)$", "recommendation"),
    ]

    # 策略2: 中文标记
    cn_patterns = [
        (r"(?:^|\n)情况[：:\s]+(.+?)(?=\n背景[：:\s]|\n评估[：:\s]|\n建议[：:\s]|$)", "situation"),
        (r"(?:^|\n)背景[：:\s]+(.+?)(?=\n评估[：:\s]|\n建议[：:\s]|$)", "background"),
        (r"(?:^|\n)评估[：:\s]+(.+?)(?=\n建议[：:\s]|$)", "assessment"),
        (r"(?:^|\n)建议[：:\s]+(.+?)$", "recommendation"),
    ]

    # 策略3: 段落分割（按双换行符）
    paragraphs = re.split(r"\n\s*\n", text)
    if len(paragraphs) >= 4:
        result["situation"] = paragraphs[0].strip()
        result["background"] = paragraphs[1].strip() if len(paragraphs) > 1 else None
        result["assessment"] = paragraphs[2].strip() if len(paragraphs) > 2 else None
        result["recommendation"] = paragraphs[3].strip() if len(paragraphs) > 3 else None

    # 尝试英文标记
    for pattern, field in en_patterns:
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match and result.get(field) is None:
            result[field] = match.group(1).strip()

    # 尝试中文标记
    for pattern, field in cn_patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match and result.get(field) is None:
            result[field] = match.group(1).strip()

    # 标记缺失字段
    sbar_keys = ["situation", "background", "assessment", "recommendation"]
    result["missing_fields"] = [k for k in sbar_keys if not result.get(k)]

    # 计算解析置信度
    non_null = sum(1 for k in sbar_keys if result.get(k))
    result["parsing_confidence"] = non_null / 4.0
    result["is_complete"] = len(result["missing_fields"]) == 0

    return result


def validate_sbar_fields(situation: Optional[str], background: Optional[str],
                         assessment: Optional[str], recommendation: Optional[str]) -> Dict[str, Any]:
    """
    校验SBAR四字段的完整性和质量。

    Args:
        situation: Situation字段内容
        background: Background字段内容
        assessment: Assessment字段内容
        recommendation: Recommendation字段内容

    Returns:
        校验结果字典
        {
            "is_valid": bool,
            "field_lengths": Dict[str, int],
            "warnings": List[str],
            "errors": List[str]
        }
    """
    fields = {
        "situation": situation,
        "background": background,
        "assessment": assessment,
        "recommendation": recommendation
    }

    result = {
        "is_valid": True,
        "field_lengths": {},
        "warnings": [],
        "errors": []
    }

    for name, value in fields.items():
        if value is None or not str(value).strip():
            result["errors"].append(f"字段 [{name}] 不能为空")
            result["is_valid"] = False
        else:
            result["field_lengths"][name] = len(str(value).strip())

    # 长度警告
    for name, length in result["field_lengths"].items():
        if length < 10:
            result["warnings"].append(f"字段 [{name}] 内容过短（{length}字符），可能信息不足")

    return result


def extract_patient_info(record: Dict[str, Any]) -> Dict[str, Optional[str]]:
    """
    从记录中提取患者基本信息。

    Args:
        record: SBAR交班记录

    Returns:
        患者信息字典
    """
    return {
        "patient_id": record.get("PatientID") or record.get("patient_id") or record.get("PatientID"),
        "datetime": record.get("Datetime") or record.get("datetime") or record.get("time"),
        "dept": record.get("Dept") or record.get("dept") or record.get("department"),
        "nurse": record.get("Nurse") or record.get("nurse") or record.get("nurse_name"),
        "role": record.get("Role") or record.get("role")
    }


class SBARParser:
    """SBAR解析器类，支持批量解析和配置"""

    def __init__(self, strict_mode: bool = False):
        """
        初始化SBAR解析器。

        Args:
            strict_mode: 严格模式，要求所有字段都必须存在
        """
        self.strict_mode = strict_mode
        self.stats = {
            "total": 0,
            "structured": 0,
            "free_text": 0,
            "complete": 0,
            "incomplete": 0
        }

    def parse(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析单条记录。

        Args:
            record: SBAR交班记录

        Returns:
            解析结果
        """
        self.stats["total"] += 1
        result = parse_sbar_record(record)

        if result["parsing_mode"] == "structured":
            self.stats["structured"] += 1
        else:
            self.stats["free_text"] += 1

        if result["is_complete"]:
            self.stats["complete"] += 1
        else:
            self.stats["incomplete"] += 1

        # 添加患者信息
        result["patient_info"] = extract_patient_info(record)

        # 严格模式下始终进行字段验证
        if self.strict_mode:
            validation = validate_sbar_fields(
                result.get("situation"),
                result.get("background"),
                result.get("assessment"),
                result.get("recommendation")
            )
            result["validation"] = validation

        return result

    def parse_batch(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        批量解析记录。

        Args:
            records: SBAR交班记录列表

        Returns:
            解析结果列表
        """
        return [self.parse(record) for record in records]

    def get_stats(self) -> Dict[str, int]:
        """获取解析统计信息"""
        return self.stats.copy()
