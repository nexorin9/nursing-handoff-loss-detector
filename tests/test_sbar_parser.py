"""
SBAR解析器测试用例
"""

import pytest
from src.sbar_parser import (
    parse_sbar_record,
    parse_sbar_text,
    validate_sbar_fields,
    extract_patient_info,
    SBARParser
)


class TestParseSBARRecord:
    """测试parse_sbar_record函数"""

    def test_structured_input(self):
        """测试结构化字段输入"""
        record = {
            "Situation": "3床王某某，女，62岁，今晨5:30诉胸闷",
            "Background": "高血压病史8年",
            "Assessment": "心电图示房颤",
            "Recommendation": "继续监测心率血压"
        }
        result = parse_sbar_record(record)

        assert result["situation"] == "3床王某某，女，62岁，今晨5:30诉胸闷"
        assert result["background"] == "高血压病史8年"
        assert result["assessment"] == "心电图示房颤"
        assert result["recommendation"] == "继续监测心率血压"
        assert result["parsing_mode"] == "structured"
        assert result["is_complete"] is True
        assert result["missing_fields"] == []

    def test_structured_input_lowercase(self):
        """测试小写字段名结构化输入"""
        record = {
            "situation": "患者胸闷",
            "background": "高血压病史",
            "assessment": "心率偏快",
            "recommendation": "继续观察"
        }
        result = parse_sbar_record(record)

        assert result["is_complete"] is True
        assert result["parsing_mode"] == "structured"

    def test_missing_fields(self):
        """测试字段缺失情况"""
        record = {
            "Situation": "患者胸闷",
            "Background": None,
            "Assessment": "心率偏快",
            "Recommendation": ""
        }
        result = parse_sbar_record(record)

        assert result["is_complete"] is False
        assert "background" in result["missing_fields"]
        assert "recommendation" in result["missing_fields"]
        assert result["background"] is None
        assert result["recommendation"] is None

    def test_raw_text_input(self):
        """测试自由文本输入"""
        record = {
            "raw_text": "S: 患者胸闷心悸\nB: 高血压病史8年\nA: 心电图示房颤\nR: 继续监测"
        }
        result = parse_sbar_record(record)

        assert result["parsing_mode"] == "free_text"
        assert "患者胸闷心悸" in result["situation"]
        assert "高血压病史8年" in result["background"]

    def test_chinese_marker_text(self):
        """测试中文标记自由文本"""
        record = {
            "text": "情况：患者发热38.5度\n背景：感冒3天\n评估：肺部有湿啰音\n建议：完善胸片检查"
        }
        result = parse_sbar_record(record)

        assert result["parsing_mode"] == "free_text"
        assert result["is_complete"] is True
        assert "患者发热38.5度" in result["situation"]

    def test_empty_record(self):
        """测试空记录"""
        record = {}
        result = parse_sbar_record(record)

        assert result["is_complete"] is False
        assert result["parsing_mode"] is None
        assert len(result["missing_fields"]) == 4


class TestParseSBARText:
    """测试parse_sbar_text函数"""

    def test_english_markers(self):
        """测试英文标记分割"""
        text = "S: 患者胸闷\nB: 高血压病史8年\nA: 心电图示房颤\nR: 继续监测"
        result = parse_sbar_text(text)

        assert result["is_complete"] is True
        assert result["parsing_confidence"] == 1.0
        assert "患者胸闷" in result["situation"]
        assert "高血压病史8年" in result["background"]

    def test_chinese_markers(self):
        """测试中文标记分割"""
        text = "情况：患者发热\n背景：感冒3天\n评估：肺部感染\n建议：抗生素治疗"
        result = parse_sbar_text(text)

        assert result["is_complete"] is True
        assert "患者发热" in result["situation"]

    def test_paragraph_split(self):
        """测试段落分割"""
        text = "患者胸闷心悸\n\n高血压病史8年糖尿病史5年\n\n心电图示房颤\n\n继续监测心率血压"
        result = parse_sbar_text(text)

        assert result["situation"] == "患者胸闷心悸"
        assert "高血压病史8年糖尿病史5年" in result["background"]

    def test_partial_content(self):
        """测试部分内容"""
        text = "S: 患者胸闷\nB: 高血压病史\nA: 房颤"
        result = parse_sbar_text(text)

        assert result["is_complete"] is False
        assert result["recommendation"] is None
        assert "recommendation" in result["missing_fields"]
        assert result["parsing_confidence"] == 0.75

    def test_empty_text(self):
        """测试空文本"""
        result = parse_sbar_text("")

        assert result["situation"] is None
        assert result["is_complete"] is False
        assert result["parsing_confidence"] == 0.0


class TestValidateSBARFields:
    """测试validate_sbar_fields函数"""

    def test_valid_fields(self):
        """测试有效字段"""
        result = validate_sbar_fields(
            "患者胸闷",
            "高血压病史8年",
            "心电图示房颤",
            "继续监测"
        )

        assert result["is_valid"] is True
        assert len(result["errors"]) == 0
        assert result["field_lengths"]["situation"] == 4

    def test_empty_situation(self):
        """测试空Situation字段"""
        result = validate_sbar_fields(
            None,
            "高血压病史8年",
            "心电图示房颤",
            "继续监测"
        )

        assert result["is_valid"] is False
        assert any("situation" in e for e in result["errors"])

    def test_short_field_warning(self):
        """测试字段过短警告"""
        result = validate_sbar_fields(
            "胸",
            "高血压病史8年",
            "房颤",
            "监测"
        )

        assert len(result["warnings"]) > 0


class TestExtractPatientInfo:
    """测试extract_patient_info函数"""

    def test_full_record(self):
        """测试完整记录"""
        record = {
            "PatientID": "P001",
            "Datetime": "2026-03-15 07:30",
            "Dept": "心内科",
            "Nurse": "张丽",
            "Role": "责任护士"
        }
        info = extract_patient_info(record)

        assert info["patient_id"] == "P001"
        assert info["datetime"] == "2026-03-15 07:30"
        assert info["dept"] == "心内科"
        assert info["nurse"] == "张丽"
        assert info["role"] == "责任护士"

    def test_alternate_field_names(self):
        """测试替代字段名"""
        record = {
            "patient_id": "P002",
            "datetime": "2026-03-15 08:00",
            "dept": "呼吸科",
            "nurse": "刘洋",
            "role": "值班护士"
        }
        info = extract_patient_info(record)

        assert info["patient_id"] == "P002"
        assert info["dept"] == "呼吸科"


class TestSBARParser:
    """测试SBARParser类"""

    def test_batch_parse(self):
        """测试批量解析"""
        parser = SBARParser()
        records = [
            {
                "Situation": "患者胸闷",
                "Background": "高血压病史",
                "Assessment": "房颤",
                "Recommendation": "监测"
            },
            {
                "Situation": "患者发热",
                "Background": "感冒",
                "Assessment": "感染",
                "Recommendation": "检查"
            }
        ]

        results = parser.parse_batch(records)

        assert len(results) == 2
        assert all(r["is_complete"] for r in results)
        stats = parser.get_stats()
        assert stats["total"] == 2
        assert stats["complete"] == 2

    def test_strict_mode(self):
        """测试严格模式"""
        parser = SBARParser(strict_mode=True)
        record = {
            "Situation": "胸",
            "Background": "高血压",
            "Assessment": "房颤",
            "Recommendation": "监测"
        }

        result = parser.parse(record)

        assert "validation" in result
        assert len(result["validation"]["warnings"]) > 0
