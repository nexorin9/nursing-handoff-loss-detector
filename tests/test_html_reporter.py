"""
HTML报告生成器测试
"""

import pytest
from pathlib import Path
import tempfile
import os

# 测试需要 jinja2
pytest.importorskip("jinja2", reason="jinja2 required for HTML reporter")

from src.html_reporter import (
    generate_html_report,
    generate_html_report_string,
    build_dept_heatmap,
    build_timelines_by_patient,
    get_template_dir
)


# 测试数据
SAMPLE_RESULTS = {
    "summary": {
        "total": 15,
        "total_patients": 3,
        "loss_count": 5,
        "by_severity": {
            "CRITICAL": 2,
            "WARNING": 2,
            "INFO": 1
        },
        "by_loss_type": {
            "CompleteLoss": 3,
            "PartialLoss": 1,
            "NormalResolution": 1
        },
        "by_signal_type": {
            "Symptom": 5,
            "VitalSign": 4,
            "Diagnosis": 3,
            "Action": 2,
            "Caution": 1
        }
    },
    "patient_summaries": [
        {
            "patient_id": "P001",
            "dept": "心内科",
            "total_signals": 5,
            "total_losses": 2,
            "critical_count": 1,
            "warning_count": 1,
            "loss_results": [
                {
                    "signal_id": "Symptom:胸闷",
                    "signal_type": "Symptom",
                    "signal_value": "胸闷",
                    "loss_type": "CompleteLoss",
                    "severity": "CRITICAL",
                    "explanation_needed": True,
                    "possible_reason": "症状「胸闷」可能已缓解或消退",
                    "first_seen": "2026-03-15 07:30",
                    "last_seen": "2026-03-15 14:00",
                    "disappeared_after_record": 1,
                    "appeared_in_records": [0, 1]
                },
                {
                    "signal_id": "VitalSign:BP:156/94",
                    "signal_type": "VitalSign",
                    "signal_value": "血压156/94mmHg",
                    "loss_type": "NormalResolution",
                    "severity": "INFO",
                    "explanation_needed": False,
                    "possible_reason": "体征「BP」可能已恢复正常或已处理",
                    "first_seen": "2026-03-15 07:30",
                    "last_seen": "2026-03-15 14:00",
                    "disappeared_after_record": None,
                    "appeared_in_records": [0, 1]
                }
            ]
        },
        {
            "patient_id": "P002",
            "dept": "呼吸科",
            "total_signals": 4,
            "total_losses": 2,
            "critical_count": 1,
            "warning_count": 1,
            "loss_results": [
                {
                    "signal_id": "VitalSign:SpO2:88%",
                    "signal_type": "VitalSign",
                    "signal_value": "SpO2 88%",
                    "loss_type": "PartialLoss",
                    "severity": "WARNING",
                    "explanation_needed": True,
                    "possible_reason": "体征「SpO2」可能已恢复正常或已处理",
                    "first_seen": "2026-03-15 08:00",
                    "last_seen": "2026-03-15 08:00",
                    "disappeared_after_record": 0,
                    "appeared_in_records": [0]
                },
                {
                    "signal_id": "Symptom:发热",
                    "signal_type": "Symptom",
                    "signal_value": "发热",
                    "loss_type": "CompleteLoss",
                    "severity": "CRITICAL",
                    "explanation_needed": True,
                    "possible_reason": "症状「发热」可能已缓解或消退",
                    "first_seen": "2026-03-15 08:00",
                    "last_seen": "2026-03-15 14:30",
                    "disappeared_after_record": 1,
                    "appeared_in_records": [0, 1]
                }
            ]
        },
        {
            "patient_id": "P003",
            "dept": "神经内科",
            "total_signals": 6,
            "total_losses": 1,
            "critical_count": 0,
            "warning_count": 1,
            "loss_results": [
                {
                    "signal_id": "Symptom:意识障碍",
                    "signal_type": "Symptom",
                    "signal_value": "意识障碍",
                    "loss_type": "CompleteLoss",
                    "severity": "WARNING",
                    "explanation_needed": True,
                    "possible_reason": "症状「意识障碍」可能已缓解或消退",
                    "first_seen": "2026-03-16 07:00",
                    "last_seen": "2026-03-16 13:00",
                    "disappeared_after_record": 1,
                    "appeared_in_records": [0, 1]
                }
            ]
        }
    ],
    "results": []
}


class TestBuildDeptHeatmap:
    """测试科室热力图构建"""

    def test_build_heatmap_basic(self):
        """测试基本热力图构建"""
        results = SAMPLE_RESULTS["results"]
        patient_summaries = SAMPLE_RESULTS["patient_summaries"]

        heatmap = build_dept_heatmap(results, patient_summaries)

        assert "心内科" in heatmap
        assert "呼吸科" in heatmap
        assert "神经内科" in heatmap

        # 心内科
        assert heatmap["心内科"]["CompleteLoss"]["count"] == 1
        assert heatmap["心内科"]["NormalResolution"]["count"] == 1

        # 呼吸科
        assert heatmap["呼吸科"]["CompleteLoss"]["count"] == 1
        assert heatmap["呼吸科"]["PartialLoss"]["count"] == 1

        # 神经内科
        assert heatmap["神经内科"]["CompleteLoss"]["count"] == 1

    def test_build_heatmap_empty(self):
        """测试空数据"""
        heatmap = build_dept_heatmap([], [])
        assert heatmap == {}


class TestBuildTimelinesByPatient:
    """测试时间线构建"""

    def test_build_timelines_basic(self):
        """测试基本时间线构建"""
        results = SAMPLE_RESULTS["results"]
        patient_summaries = SAMPLE_RESULTS["patient_summaries"]

        timelines = build_timelines_by_patient(results, patient_summaries)

        assert "P001" in timelines
        assert "P002" in timelines
        assert "P003" in timelines

        assert len(timelines["P001"]) == 2  # 2条丢失结果
        assert timelines["P001"][0]["resolution_status"] == "lost"
        assert timelines["P001"][1]["resolution_status"] == "resolved"

    def test_build_timelines_empty(self):
        """测试空数据"""
        timelines = build_timelines_by_patient([], [])
        assert timelines == {}


class TestHtmlReportGeneration:
    """测试HTML报告生成"""

    def test_template_dir_exists(self):
        """测试模板目录存在"""
        template_dir = get_template_dir()
        assert template_dir.exists()

    def test_generate_html_report_string(self):
        """测试生成HTML字符串"""
        html = generate_html_report_string(SAMPLE_RESULTS, "测试报告")

        assert isinstance(html, str)
        assert len(html) > 0
        assert "测试报告" in html
        assert "P001" in html
        assert "心内科" in html

    def test_generate_html_report_file(self):
        """测试生成HTML文件"""
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.html',
            delete=False,
            encoding='utf-8'
        ) as f:
            temp_path = f.name

        try:
            generate_html_report(SAMPLE_RESULTS, temp_path, "测试报告文件")

            assert os.path.exists(temp_path)
            with open(temp_path, 'r', encoding='utf-8') as f:
                content = f.read()

            assert "测试报告文件" in content
            assert "P001" in content
            assert "心内科" in content
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def test_generate_with_no_losses(self):
        """测试无丢失场景"""
        no_loss_results = {
            "summary": {
                "total": 5,
                "total_patients": 2,
                "loss_count": 0,
                "by_severity": {},
                "by_loss_type": {},
                "by_signal_type": {"Symptom": 3, "VitalSign": 2}
            },
            "patient_summaries": [
                {
                    "patient_id": "P001",
                    "dept": "心内科",
                    "total_signals": 3,
                    "total_losses": 0,
                    "critical_count": 0,
                    "warning_count": 0,
                    "loss_results": []
                }
            ],
            "results": []
        }

        html = generate_html_report_string(no_loss_results, "无丢失报告")
        assert "无信息丢失" in html or "交班质量良好" in html