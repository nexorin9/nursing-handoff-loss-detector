"""
临床信息点提取器测试
"""

import pytest
from src.signal_extractor import (
    SignalType,
    ClinicalSignal,
    extract_signals,
    extract_vital_signals,
    extract_symptom_signals,
    extract_diagnosis_signals,
    extract_action_signals,
    extract_caution_signals,
    signals_to_dict,
    SignalExtractor,
)


class TestVitalSignals:
    """生命体征提取测试"""

    def test_extract_blood_pressure(self):
        """测试血压提取"""
        text = "BP: 140/90 mmHg, 患者血压偏高"
        signals = extract_vital_signals(text, "situation")

        assert len(signals) >= 1
        bp_signal = next((s for s in signals if "血压" in s.value), None)
        assert bp_signal is not None
        assert "140/90" in bp_signal.value
        assert bp_signal.type == SignalType.VITAL_SIGN.value
        assert bp_signal.section == "situation"
        assert bp_signal.confidence == 0.95

    def test_extract_blood_pressure_chinese(self):
        """测试中文血压格式提取"""
        text = "血压：120/80"
        signals = extract_vital_signals(text, "assessment")
        assert len(signals) >= 1
        assert any("120/80" in s.value for s in signals)

    def test_extract_temperature(self):
        """测试体温提取"""
        text = "T: 38.5℃"
        signals = extract_vital_signals(text, "situation")
        assert len(signals) >= 1
        temp_signal = next((s for s in signals if "体温" in s.value), None)
        assert temp_signal is not None
        assert "38.5" in temp_signal.value
        assert "发热" in temp_signal.value

    def test_extract_heart_rate(self):
        """测试心率提取"""
        text = "HR: 95bpm, 稍快"
        signals = extract_vital_signals(text, "assessment")
        assert len(signals) >= 1
        hr_signal = next((s for s in signals if "心率" in s.value), None)
        assert hr_signal is not None
        assert "95" in hr_signal.value
        assert "正常" in hr_signal.value

    def test_extract_respiratory_rate(self):
        """测试呼吸频率提取"""
        text = "RR: 22次/分"
        signals = extract_vital_signals(text, "assessment")
        assert len(signals) >= 1
        rr_signal = next((s for s in signals if "呼吸" in s.value), None)
        assert rr_signal is not None
        assert "22" in rr_signal.value

    def test_extract_spo2(self):
        """测试血氧饱和度提取"""
        text = "SpO2: 88%"
        signals = extract_vital_signals(text, "assessment")
        assert len(signals) >= 1
        spo2_signal = next((s for s in signals if "SpO2" in s.value), None)
        assert spo2_signal is not None
        assert "88" in spo2_signal.value
        assert "低氧血症" in spo2_signal.value

    def test_extract_blood_glucose(self):
        """测试血糖提取"""
        text = "血糖: 180mg/dL"
        signals = extract_vital_signals(text, "assessment")
        assert len(signals) >= 1
        bg_signal = next((s for s in signals if "血糖" in s.value), None)
        assert bg_signal is not None
        assert "180" in bg_signal.value

    def test_empty_text(self):
        """测试空文本"""
        signals = extract_vital_signals("", "situation")
        assert len(signals) == 0

        signals = extract_vital_signals(None, "situation")
        assert len(signals) == 0


class TestSymptomSignals:
    """症状提取测试"""

    def test_extract_pain_symptoms(self):
        """测试疼痛症状提取"""
        text = "患者主诉胸痛，疼痛明显"
        signals = extract_symptom_signals(text, "situation")
        assert len(signals) >= 1
        pain_signal = next((s for s in signals if "痛" in s.value), None)
        assert pain_signal is not None

    def test_extract_respiratory_symptoms(self):
        """测试呼吸系统症状"""
        text = "咳嗽咳痰3天，伴气促"
        signals = extract_symptom_signals(text, "situation")
        symptom_values = [s.value for s in signals]
        assert any("咳嗽" in v or "咳痰" in v for v in symptom_values)

    def test_extract_gi_symptoms(self):
        """测试消化系统症状"""
        text = "恶心呕吐，腹胀，食欲不振"
        signals = extract_symptom_signals(text, "situation")
        assert len(signals) >= 2

    def test_symptom_severity(self):
        """测试症状严重程度判断"""
        text = "患者诉剧烈胸痛"
        signals = extract_symptom_signals(text, "situation")
        assert len(signals) >= 1
        # 严重修饰词应被捕获（剧烈被归一化为严重）
        severe_signal = next((s for s in signals if "严重" in s.value and "胸痛" in s.value), None)
        assert severe_signal is not None


class TestDiagnosisSignals:
    """诊断提取测试"""

    def test_extract_cardiovascular_diagnosis(self):
        """测试心血管诊断提取"""
        text = "冠心病，心功能III级"
        signals = extract_diagnosis_signals(text, "background")
        assert len(signals) >= 1
        diag_signal = next((s for s in signals if "冠心病" in s.value), None)
        assert diag_signal is not None

    def test_extract_respiratory_diagnosis(self):
        """测试呼吸系统诊断"""
        text = "社区获得性肺炎"
        signals = extract_diagnosis_signals(text, "assessment")
        assert len(signals) >= 1

    def test_extract_diabetes(self):
        """测试糖尿病诊断"""
        text = "2型糖尿病，血糖控制不佳"
        signals = extract_diagnosis_signals(text, "background")
        assert len(signals) >= 1


class TestActionSignals:
    """处置/动作提取测试"""

    def test_extract_medication_action(self):
        """测试用药处置提取"""
        text = "给予头孢曲松2g静脉滴注"
        signals = extract_action_signals(text, "recommendation")
        assert len(signals) >= 1

    def test_extract_examination_action(self):
        """测试检查处置"""
        text = "急查血常规、肝肾功能"
        signals = extract_action_signals(text, "recommendation")
        action_values = [s.value for s in signals]
        assert any("血常规" in v for v in action_values)

    def test_extract_nursing_action(self):
        """测试护理处置"""
        text = "定时翻身拍背，口腔护理"
        signals = extract_action_signals(text, "recommendation")
        assert len(signals) >= 2

    def test_action_not_done(self):
        """测试未执行动作"""
        text = "患者暂未用药"
        signals = extract_action_signals(text, "situation")
        # 未执行的应该降低置信度
        assert len(signals) >= 1


class TestCautionSignals:
    """注意事项提取测试"""

    def test_extract_allergy_caution(self):
        """测试过敏史提取"""
        text = "患者有青霉素过敏史"
        signals = extract_caution_signals(text, "background")
        assert len(signals) >= 1
        caution_signal = next((s for s in signals if "过敏" in s.value), None)
        assert caution_signal is not None
        assert caution_signal.confidence == 0.95

    def test_extract_fall_risk(self):
        """测试跌倒风险"""
        text = "患者有跌倒风险，需防跌倒护理"
        signals = extract_caution_signals(text, "caution")
        assert len(signals) >= 1

    def test_extract_pressure_injury(self):
        """测试压疮风险"""
        text = "Braden评分12分，压疮风险高"
        signals = extract_caution_signals(text, "assessment")
        assert len(signals) >= 1

    def test_extract_tube_caution(self):
        """测试管道风险"""
        text = "患者保留胃管，注意管道固定"
        signals = extract_caution_signals(text, "recommendation")
        assert len(signals) >= 1


class TestExtractSignalsIntegration:
    """信息点提取集成测试"""

    def test_extract_from_complete_sbar(self):
        """测试从完整SBAR记录提取"""
        record = {
            "situation": "患者男，65岁，因胸痛2小时入院。BP: 150/95mmHg，HR: 88bpm",
            "background": "冠心病史5年，高血压病史10年，青霉素过敏史",
            "assessment": "考虑急性冠脉综合征，心功能II-III级",
            "recommendation": "1. 卧床休息，心电监护 2. 抗血小板聚集 3. 急查心肌酶谱"
        }

        signals = extract_signals(record)

        # 应该有多种类型的信号
        types = set(s.type for s in signals)
        assert len(types) >= 3  # 至少包含体征、诊断、处置

        # 检查血压被提取
        vital_signals = [s for s in signals if s.type == SignalType.VITAL_SIGN.value]
        assert len(vital_signals) >= 2  # 血压和心率

        # 检查过敏史被提取
        caution_signals = [s for s in signals if s.type == SignalType.CAUTION.value]
        assert len(caution_signals) >= 1

    def test_extract_from_partial_sbar(self):
        """测试从不完整SBAR记录提取"""
        record = {
            "situation": "患者发热3天，咳嗽",
            "background": None,
            "assessment": "肺部感染？",
            "recommendation": "胸部CT检查"
        }

        signals = extract_signals(record)
        assert len(signals) >= 2

    def test_extract_from_empty_sbar(self):
        """测试从空SBAR记录提取"""
        record = {
            "situation": None,
            "background": None,
            "assessment": None,
            "recommendation": None
        }

        signals = extract_signals(record)
        assert len(signals) == 0


class TestSignalExtractorClass:
    """SignalExtractor类测试"""

    def test_extractor_stats(self):
        """测试提取器统计功能"""
        extractor = SignalExtractor()

        record = {
            "situation": "BP: 120/80mmHg, 胸痛",
            "background": "冠心病史",
            "assessment": "心绞痛？",
            "recommendation": "心电图检查"
        }

        signals = extractor.extract(record)
        stats = extractor.get_stats()

        assert stats["total_signals"] >= 3
        assert stats["by_type"][SignalType.VITAL_SIGN.value] >= 1
        assert stats["by_section"]["situation"] >= 1

    def test_batch_extract(self):
        """测试批量提取"""
        extractor = SignalExtractor()

        records = [
            {"situation": "BP: 130/85", "background": "高血压", "assessment": None, "recommendation": None},
            {"situation": "T: 38.0", "background": None, "assessment": "感染?", "recommendation": "抗生素"}
        ]

        results = extractor.extract_batch(records)
        assert len(results) == 2
        assert all(isinstance(r, list) for r in results)


class TestSignalsToDict:
    """信号转换测试"""

    def test_signals_to_dict(self):
        """测试信号列表转字典"""
        signals = [
            ClinicalSignal(
                type=SignalType.VITAL_SIGN.value,
                value="血压120/80mmHg",
                section="situation",
                confidence=0.95,
                raw_match="BP: 120/80mmHg",
                normalized="BP:120/80"
            )
        ]

        result = signals_to_dict(signals)
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["type"] == SignalType.VITAL_SIGN.value
        assert result[0]["value"] == "血压120/80mmHg"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
