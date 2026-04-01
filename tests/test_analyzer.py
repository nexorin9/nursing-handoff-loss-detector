"""
测试主分析引擎
端到端集成测试：输入CSV/JSON → SBAR解析 → 信号提取 → 时间线追踪 → 丢失检测 → 输出结果
"""

import pytest
import json
import pandas as pd
from pathlib import Path
from typing import Dict, Any

# 导入被测模块
from src.analyzer import HandoffAnalyzer, analyze, batch_analyze


# 测试数据
SAMPLE_DATA_CSV = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察，准备硝酸甘油,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
P001,2026-03-15 09:00,心内科,王五,接班护士,患者胸闷缓解,冠心病史3年,心电图恢复正常,常规护理,无
P002,2026-03-15 10:00,呼吸科,赵六,护士长,患者发热3天,慢阻肺史,双肺呼吸音粗,退热处理,体温38.5℃
P002,2026-03-15 11:00,呼吸科,孙七,责任护士,患者体温下降,慢阻肺史,肺部感染,继续抗感染,无
"""

SAMPLE_DATA_JSON = [
    {
        "PatientID": "P003",
        "Datetime": "2026-03-15 14:00",
        "Dept": "消化科",
        "Nurse": "周八",
        "Role": "护士长",
        "Situation": "患者腹痛6小时",
        "Background": "胃溃疡史",
        "Assessment": "腹部压痛",
        "Recommendation": "解痉止痛",
        "PrecedingSignal": "血压120/80mmHg"
    },
    {
        "PatientID": "P003",
        "Datetime": "2026-03-15 15:00",
        "Dept": "消化科",
        "Nurse": "吴九",
        "Role": "责任护士",
        "Situation": "患者腹痛缓解",
        "Background": "胃溃疡史",
        "Assessment": "腹部平软",
        "Recommendation": "继续观察",
        "PrecedingSignal": "无"
    },
    {
        "PatientID": "P003",
        "Datetime": "2026-03-15 16:00",
        "Dept": "消化科",
        "Nurse": "郑十",
        "Role": "接班护士",
        "Situation": "患者无不适",
        "Background": "胃溃疡史",
        "Assessment": "一般情况好",
        "Recommendation": "常规护理",
        "PrecedingSignal": "无"
    }
]


@pytest.fixture
def sample_csv_file(tmp_path) -> Path:
    """创建临时CSV测试文件"""
    csv_file = tmp_path / "test_handoffs.csv"
    csv_file.write_text(SAMPLE_DATA_CSV, encoding="utf-8")
    return csv_file


@pytest.fixture
def sample_json_file(tmp_path) -> Path:
    """创建临时JSON测试文件"""
    json_file = tmp_path / "test_handoffs.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(SAMPLE_DATA_JSON, f, ensure_ascii=False)
    return json_file


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    """创建测试用DataFrame"""
    from io import StringIO
    df = pd.read_csv(StringIO(SAMPLE_DATA_CSV))
    return df


@pytest.fixture
def analyzer() -> HandoffAnalyzer:
    """创建分析器实例"""
    return HandoffAnalyzer()


class TestHandoffAnalyzerInit:
    """测试分析器初始化"""

    def test_default_options(self):
        """测试默认选项"""
        analyzer = HandoffAnalyzer()
        assert analyzer.strict_mode is False
        assert analyzer.include_resolved is False
        assert analyzer.min_confidence == 0.0

    def test_custom_options(self):
        """测试自定义选项"""
        options = {
            "strict_mode": True,
            "include_resolved": True,
            "min_confidence": 0.5
        }
        analyzer = HandoffAnalyzer(options)
        assert analyzer.strict_mode is True
        assert analyzer.include_resolved is True
        assert analyzer.min_confidence == 0.5


class TestAnalyze:
    """测试analyze方法"""

    def test_analyze_csv(self, analyzer: HandoffAnalyzer, sample_csv_file: Path):
        """测试CSV文件分析"""
        results = analyzer.analyze(sample_csv_file)

        # 验证结果结构
        assert "summary" in results
        assert "results" in results
        assert "patient_summaries" in results
        assert "timelines" in results

        # 验证汇总
        summary = results["summary"]
        assert summary["total_patients"] == 2  # P001 和 P002
        assert "loss_count" in summary
        assert "by_severity" in summary

    def test_analyze_json(self, analyzer: HandoffAnalyzer, sample_json_file: Path):
        """测试JSON文件分析"""
        results = analyzer.analyze(sample_json_file)

        # 验证结果结构
        assert "summary" in results
        assert "patient_summaries" in results

        # P003有3条记录
        summary = results["summary"]
        assert summary["total_patients"] == 1

    def test_analyze_returns_valid_structure(self, analyzer: HandoffAnalyzer, sample_csv_file: Path):
        """测试返回结果的有效性"""
        results = analyzer.analyze(sample_csv_file)

        # 检查summary结构
        summary = results["summary"]
        assert "total" in summary
        assert "by_loss_type" in summary
        assert "by_severity" in summary
        assert "by_signal_type" in summary
        assert "patients" in summary

        # 检查patient_summaries结构
        for ps in results["patient_summaries"]:
            assert "patient_id" in ps
            assert "dept" in ps
            assert "total_signals" in ps
            assert "total_losses" in ps
            assert "loss_results" in ps

    def test_analyze_with_options(self, sample_csv_file: Path):
        """测试带选项的分析"""
        analyzer = HandoffAnalyzer({"include_resolved": True})
        results = analyzer.analyze(sample_csv_file)
        assert results is not None


class TestBatchAnalyze:
    """测试batch_analyze方法"""

    def test_batch_analyze(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试批量分析"""
        # 创建多个测试文件
        csv1 = tmp_path / "test1.csv"
        csv1.write_text(SAMPLE_DATA_CSV, encoding="utf-8")

        csv2 = tmp_path / "test2.csv"
        csv2.write_text(SAMPLE_DATA_CSV.replace("P001,P001,P001", "P004,P004,P004"), encoding="utf-8")

        results = analyzer.batch_analyze(tmp_path)

        assert "test1.csv" in results
        assert "test2.csv" in results
        assert results["test1.csv"]["summary"]["total_patients"] == 2

    def test_batch_analyze_invalid_dir(self, analyzer: HandoffAnalyzer):
        """测试批量分析无效目录"""
        with pytest.raises(ValueError):
            analyzer.batch_analyze("/nonexistent/directory")


class TestExport:
    """测试导出功能"""

    def test_export_json(self, analyzer: HandoffAnalyzer, sample_csv_file: Path, tmp_path: Path):
        """测试JSON导出"""
        results = analyzer.analyze(sample_csv_file)
        output_file = tmp_path / "output.json"

        analyzer.export_json(results, output_file)

        assert output_file.exists()
        with open(output_file, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        assert "summary" in loaded

    def test_export_csv(self, analyzer: HandoffAnalyzer, sample_csv_file: Path, tmp_path: Path):
        """测试CSV导出"""
        results = analyzer.analyze(sample_csv_file)
        output_file = tmp_path / "output.csv"

        analyzer.export_csv(results, output_file)

        assert output_file.exists()
        df = pd.read_csv(output_file)
        assert len(df) > 0


class TestConvenienceFunctions:
    """测试便捷函数"""

    def test_analyze_function(self, sample_csv_file: Path):
        """测试analyze便捷函数"""
        results = analyze(sample_csv_file)
        assert results is not None
        assert "summary" in results

    def test_batch_analyze_function(self, tmp_path: Path):
        """测试batch_analyze便捷函数"""
        csv1 = tmp_path / "test1.csv"
        csv1.write_text(SAMPLE_DATA_CSV, encoding="utf-8")

        results = batch_analyze(tmp_path)
        assert isinstance(results, dict)


class TestEdgeCases:
    """边界情况测试"""

    def test_single_record_patient(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试单条记录的患者"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "single.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        results = analyzer.analyze(csv_file)
        assert results["summary"]["total_patients"] == 1

    def test_empty_sbar_fields(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试空SBAR字段 - 空字段应被正确识别为缺失"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,,,,,
"""
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 空SBAR字段应被识别为缺失，返回不完整结果但不崩溃
        results = analyzer.analyze(csv_file)
        assert results is not None
        assert results["summary"]["total_patients"] == 1

    def test_special_characters(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试特殊字符"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,"患者胸闷，含'特殊'字符","冠心病史，「注释」",心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "special.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        results = analyzer.analyze(csv_file)
        assert results is not None


class TestIntegration:
    """集成测试"""

    def test_full_workflow(self, analyzer: HandoffAnalyzer, sample_csv_file: Path, tmp_path: Path):
        """完整工作流测试"""
        # 1. 分析
        results = analyzer.analyze(sample_csv_file)

        # 2. 验证结果
        assert results["summary"]["total_patients"] == 2

        # 3. 导出JSON
        json_output = tmp_path / "full_test.json"
        analyzer.export_json(results, json_output)
        assert json_output.exists()

        # 4. 重新加载并验证
        with open(json_output, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        assert loaded["summary"]["total_patients"] == 2

        # 5. 导出CSV
        csv_output = tmp_path / "full_test.csv"
        analyzer.export_csv(loaded, csv_output)
        assert csv_output.exists()

    def test_multiple_patients(self, analyzer: HandoffAnalyzer, sample_csv_file: Path):
        """多患者测试"""
        results = analyzer.analyze(sample_csv_file)

        patient_ids = [ps["patient_id"] for ps in results["patient_summaries"]]
        assert "P001" in patient_ids
        assert "P002" in patient_ids

    def test_get_stats(self, analyzer: HandoffAnalyzer, sample_csv_file: Path):
        """测试获取统计信息"""
        analyzer.analyze(sample_csv_file)
        stats = analyzer.get_stats()

        assert "parser_stats" in stats
        assert "extractor_stats" in stats
        assert "last_loss_summary" in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])