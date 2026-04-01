"""
信息丢失判定引擎测试
"""

import pytest
from src.loss_detector import (
    LossType, Severity,
    LossDetectionResult, ClinicalContext,
    detect_loss, detect_batch_losses,
    filter_loss_only, filter_critical, filter_warning,
    LossDetector, _infer_possible_reason, _determine_severity
)
from src.signal_tracker import SignalTimeline


class TestLossTypeEnum:
    """测试丢失类型枚举"""

    def test_loss_types_exist(self):
        assert LossType.COMPLETE_LOSS.value == "CompleteLoss"
        assert LossType.PARTIAL_LOSS.value == "PartialLoss"
        assert LossType.NORMAL_RESOLUTION.value == "NormalResolution"
        assert LossType.NO_LOSS.value == "NoLoss"


class TestSeverityEnum:
    """测试严重度枚举"""

    def test_severity_levels(self):
        assert Severity.CRITICAL.value == "CRITICAL"
        assert Severity.WARNING.value == "WARNING"
        assert Severity.INFO.value == "INFO"


class TestDetectLoss:
    """测试detect_loss函数"""

    def test_no_loss_active_signal(self):
        """测试活跃信号（未丢失）"""
        timeline = SignalTimeline(
            signal_id="Symptom:胸闷",
            original_signals=[{"type": "Symptom", "value": "胸闷", "section": "situation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 19:00",
            last_seen_record=2,
            appeared_in=[0, 1, 2],
            disappeared_after=None,
            resolution_status="active"
        )

        result = detect_loss(timeline)

        assert result.loss_type == LossType.NO_LOSS.value
        assert result.severity == Severity.INFO.value
        assert result.explanation_needed is False

    def test_normal_resolution(self):
        """测试正常解决（如症状缓解）"""
        timeline = SignalTimeline(
            signal_id="Symptom:发热",
            original_signals=[{"type": "Symptom", "value": "发热", "section": "situation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 15:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="resolved"
        )

        result = detect_loss(timeline)

        assert result.loss_type == LossType.NORMAL_RESOLUTION.value
        assert result.severity == Severity.INFO.value
        assert result.explanation_needed is False

    def test_complete_loss_critical(self):
        """测试完全消失（高危信号）"""
        timeline = SignalTimeline(
            signal_id="Symptom:意识障碍",
            original_signals=[{"type": "Symptom", "value": "意识障碍", "section": "assessment"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.loss_type == LossType.COMPLETE_LOSS.value
        assert result.severity == Severity.CRITICAL.value
        assert result.explanation_needed is True
        assert "意识障碍" in result.possible_reason

    def test_complete_loss_warning(self):
        """测试完全消失（一般信号）"""
        timeline = SignalTimeline(
            signal_id="Symptom:腹痛",
            original_signals=[{"type": "Symptom", "value": "腹痛", "section": "situation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.loss_type == LossType.COMPLETE_LOSS.value
        assert result.severity == Severity.WARNING.value
        assert result.explanation_needed is True

    def test_partial_loss(self):
        """测试部分消失"""
        timeline = SignalTimeline(
            signal_id="VitalSign:BP:140/90",
            original_signals=[{"type": "VitalSign", "value": "血压140/90mmHg", "section": "situation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 15:00",
            last_seen_record=2,
            appeared_in=[0, 1, 2],
            disappeared_after=1,  # 在第1个记录后消失，但第2个记录又出现了
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.loss_type == LossType.PARTIAL_LOSS.value
        assert result.explanation_needed is True

    def test_vital_sign_loss(self):
        """测试生命体征丢失"""
        timeline = SignalTimeline(
            signal_id="VitalSign:SpO2:88%",
            original_signals=[{"type": "VitalSign", "value": "SpO2 88%", "section": "situation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.signal_type == "VitalSign"
        assert result.loss_type == LossType.COMPLETE_LOSS.value
        assert result.severity == Severity.CRITICAL.value  # SpO2低是危险的

    def test_diagnosis_loss(self):
        """测试诊断丢失"""
        timeline = SignalTimeline(
            signal_id="Diagnosis:肺炎",
            original_signals=[{"type": "Diagnosis", "value": "肺炎", "section": "background"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.signal_type == "Diagnosis"
        assert result.explanation_needed is True

    def test_action_loss(self):
        """测试处置丢失"""
        timeline = SignalTimeline(
            signal_id="Action:CT",
            original_signals=[{"type": "Action", "value": "CT", "section": "recommendation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.signal_type == "Action"
        assert result.explanation_needed is True

    def test_caution_loss(self):
        """测试注意事项丢失"""
        timeline = SignalTimeline(
            signal_id="Caution:坠床风险",
            original_signals=[{"type": "Caution", "value": "坠床风险", "section": "assessment"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="lost"
        )

        result = detect_loss(timeline)

        assert result.signal_type == "Caution"
        assert result.explanation_needed is True


class TestInferPossibleReason:
    """测试可能原因推断"""

    def test_symptom_reason(self):
        reason = _infer_possible_reason("Symptom:胸闷", "胸闷")
        assert "胸闷" in reason

    def test_vital_sign_reason(self):
        reason = _infer_possible_reason("VitalSign:SpO2:88%", "SpO2 88%")
        assert "SpO2" in reason or "体征" in reason

    def test_unknown_reason(self):
        reason = _infer_possible_reason("Unknown:xyz", "xyz")
        assert "不明" in reason or "人工" in reason


class TestDetermineSeverity:
    """测试严重度判定"""

    def test_critical_symptom(self):
        severity = _determine_severity("Symptom", "意识障碍", LossType.COMPLETE_LOSS.value)
        assert severity == Severity.CRITICAL.value

    def test_critical_vital_sign(self):
        severity = _determine_severity("VitalSign", "SpO2 88%", LossType.COMPLETE_LOSS.value)
        assert severity == Severity.CRITICAL.value

    def test_warning_symptom(self):
        severity = _determine_severity("Symptom", "发热", LossType.COMPLETE_LOSS.value)
        assert severity == Severity.WARNING.value

    def test_info_normal_resolution(self):
        severity = _determine_severity("Symptom", "发热", LossType.NORMAL_RESOLUTION.value)
        assert severity == Severity.INFO.value


class TestDetectBatchLosses:
    """测试批量检测"""

    def test_batch_detection(self):
        timelines = [
            SignalTimeline(
                signal_id="Symptom:胸闷",
                original_signals=[{"type": "Symptom", "value": "胸闷", "section": "situation"}],
                first_seen="2026-03-15 07:00",
                first_seen_record=0,
                last_seen="2026-03-15 19:00",
                last_seen_record=2,
                appeared_in=[0, 1, 2],
                disappeared_after=None,
                resolution_status="active"
            ),
            SignalTimeline(
                signal_id="Symptom:发热",
                original_signals=[{"type": "Symptom", "value": "发热", "section": "situation"}],
                first_seen="2026-03-15 07:00",
                first_seen_record=0,
                last_seen="2026-03-15 11:00",
                last_seen_record=1,
                appeared_in=[0, 1],
                disappeared_after=1,
                resolution_status="resolved"
            ),
            SignalTimeline(
                signal_id="Symptom:意识障碍",
                original_signals=[{"type": "Symptom", "value": "意识障碍", "section": "assessment"}],
                first_seen="2026-03-15 07:00",
                first_seen_record=0,
                last_seen="2026-03-15 11:00",
                last_seen_record=1,
                appeared_in=[0, 1],
                disappeared_after=1,
                resolution_status="lost"
            ),
        ]

        results = detect_batch_losses(timelines)

        assert len(results) == 3
        # 检查严重度
        critical_results = filter_critical(results)
        assert len(critical_results) == 1
        assert critical_results[0].signal_id == "Symptom:意识障碍"


class TestFilterFunctions:
    """测试过滤函数"""

    def test_filter_loss_only(self):
        results = [
            LossDetectionResult(
                signal_id="Symptom:胸闷",
                signal_type="Symptom",
                signal_value="胸闷",
                loss_type=LossType.NO_LOSS.value,
                severity=Severity.INFO.value,
                explanation_needed=False,
                possible_reason="",
                first_seen="",
                last_seen="",
                disappeared_after_record=None,
                appeared_in_records=[],
                original_signals=[]
            ),
            LossDetectionResult(
                signal_id="Symptom:意识障碍",
                signal_type="Symptom",
                signal_value="意识障碍",
                loss_type=LossType.COMPLETE_LOSS.value,
                severity=Severity.CRITICAL.value,
                explanation_needed=True,
                possible_reason="",
                first_seen="",
                last_seen="",
                disappeared_after_record=1,
                appeared_in_records=[0, 1],
                original_signals=[]
            ),
        ]

        filtered = filter_loss_only(results)
        assert len(filtered) == 1
        assert filtered[0].signal_id == "Symptom:意识障碍"

    def test_filter_critical(self):
        results = [
            LossDetectionResult(
                signal_id="Symptom:胸闷",
                signal_type="Symptom",
                signal_value="胸闷",
                loss_type=LossType.NO_LOSS.value,
                severity=Severity.INFO.value,
                explanation_needed=False,
                possible_reason="",
                first_seen="",
                last_seen="",
                disappeared_after_record=None,
                appeared_in_records=[],
                original_signals=[]
            ),
            LossDetectionResult(
                signal_id="Symptom:意识障碍",
                signal_type="Symptom",
                signal_value="意识障碍",
                loss_type=LossType.COMPLETE_LOSS.value,
                severity=Severity.CRITICAL.value,
                explanation_needed=True,
                possible_reason="",
                first_seen="",
                last_seen="",
                disappeared_after_record=1,
                appeared_in_records=[0, 1],
                original_signals=[]
            ),
        ]

        critical = filter_critical(results)
        assert len(critical) == 1


class TestLossDetectorClass:
    """测试LossDetector类"""

    def test_detector_initialization(self):
        detector = LossDetector()
        assert detector.results == []

    def test_detect_single(self):
        detector = LossDetector()
        timeline = SignalTimeline(
            signal_id="Symptom:发热",
            original_signals=[{"type": "Symptom", "value": "发热", "section": "situation"}],
            first_seen="2026-03-15 07:00",
            first_seen_record=0,
            last_seen="2026-03-15 11:00",
            last_seen_record=1,
            appeared_in=[0, 1],
            disappeared_after=1,
            resolution_status="resolved"
        )

        result = detector.detect(timeline)
        assert result.loss_type == LossType.NORMAL_RESOLUTION.value
        assert len(detector.results) == 1

    def test_get_loss_summary(self):
        detector = LossDetector()
        timelines = [
            SignalTimeline(
                signal_id="Symptom:意识障碍",
                original_signals=[{"type": "Symptom", "value": "意识障碍", "section": "assessment"}],
                first_seen="2026-03-15 07:00",
                first_seen_record=0,
                last_seen="2026-03-15 11:00",
                last_seen_record=1,
                appeared_in=[0, 1],
                disappeared_after=1,
                resolution_status="lost"
            ),
            SignalTimeline(
                signal_id="Symptom:发热",
                original_signals=[{"type": "Symptom", "value": "发热", "section": "situation"}],
                first_seen="2026-03-15 07:00",
                first_seen_record=0,
                last_seen="2026-03-15 11:00",
                last_seen_record=1,
                appeared_in=[0, 1],
                disappeared_after=1,
                resolution_status="resolved"
            ),
        ]

        detector.detect_batch(timelines)
        summary = detector.get_loss_summary()

        assert summary["total"] == 2
        assert summary["critical_count"] == 1
        assert summary["warning_count"] == 0
        assert summary["info_count"] == 1
        assert summary["loss_count"] == 1  # 意识障碍是lost，发热是resolved不算loss


class TestLossDetectionResult:
    """测试LossDetectionResult数据类"""

    def test_to_dict(self):
        result = LossDetectionResult(
            signal_id="Symptom:发热",
            signal_type="Symptom",
            signal_value="发热",
            loss_type=LossType.NORMAL_RESOLUTION.value,
            severity=Severity.INFO.value,
            explanation_needed=False,
            possible_reason="症状已缓解",
            first_seen="2026-03-15 07:00",
            last_seen="2026-03-15 11:00",
            disappeared_after_record=1,
            appeared_in_records=[0, 1],
            original_signals=[{"type": "Symptom", "value": "发热"}]
        )

        d = result.to_dict()
        assert d["signal_id"] == "Symptom:发热"
        assert d["loss_type"] == "NormalResolution"
        assert d["severity"] == "INFO"
