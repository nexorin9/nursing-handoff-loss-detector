"""
端到端集成测试
测试完整工作流：输入CSV/JSON → 分析 → 输出HTML+JSON+Excel
覆盖边界情况
"""

import pytest
import json
import pandas as pd
from pathlib import Path
from io import StringIO
import os

# 导入被测模块
from src.analyzer import HandoffAnalyzer, analyze, batch_analyze
from src.data_loader import DataLoader, load_and_validate, load_directory


class TestEndToEndWorkflow:
    """完整工作流端到端测试"""

    def test_csv_to_json_output(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试 CSV → 分析 → JSON 输出"""
        # 准备CSV
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察准备硝酸甘油,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
"""
        csv_file = tmp_path / "input.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 分析
        results = analyzer.analyze(csv_file)

        # 导出JSON
        json_output = tmp_path / "output.json"
        analyzer.export_json(results, json_output)

        # 验证
        assert json_output.exists()
        with open(json_output, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        assert "summary" in loaded
        assert "results" in loaded
        assert "patient_summaries" in loaded

    def test_csv_to_html_output(self, analyzer: HandoffAnalyzer, sample_csv_file: Path, tmp_path: Path):
        """测试 CSV → 分析 → HTML 报告"""
        from src.html_reporter import generate_html_report

        # 分析
        results = analyzer.analyze(sample_csv_file)

        # 生成HTML
        html_output = tmp_path / "report.html"
        generate_html_report(results, html_output, "测试报告")

        # 验证
        assert html_output.exists()
        html_content = html_output.read_text(encoding="utf-8")
        assert "<html" in html_content.lower()
        assert "测试报告" in html_content

    def test_csv_to_excel_output(self, analyzer: HandoffAnalyzer, sample_csv_file: Path, tmp_path: Path):
        """测试 CSV → 分析 → Excel 多Sheet输出"""
        from src.exporter import export_excel

        # 分析
        results = analyzer.analyze(sample_csv_file)

        # 导出Excel
        excel_output = tmp_path / "output.xlsx"
        export_excel(results, excel_output)

        # 验证
        assert excel_output.exists()

        # 读取验证Sheet
        xl = pd.ExcelFile(excel_output)
        assert "汇总统计" in xl.sheet_names
        assert "患者丢失明细" in xl.sheet_names
        assert "科室分布" in xl.sheet_names
        assert "消失信号时间线" in xl.sheet_names

    def test_full_pipeline_csv_analyze_export(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """完整流水线：CSV → 分析 → JSON+Excel+HTML"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
P001,2026-03-15 09:00,心内科,王五,接班护士,患者胸闷缓解,冠心病史3年,心电图恢复正常,常规护理,无
P002,2026-03-15 10:00,呼吸科,赵六,护士长,患者发热3天,慢阻肺史,双肺呼吸音粗,退热处理,体温38.5℃
P002,2026-03-15 11:00,呼吸科,孙七,责任护士,患者体温下降,慢阻肺史,肺部感染,继续抗感染,无
"""
        csv_file = tmp_path / "full_pipeline.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 执行分析
        results = analyzer.analyze(csv_file)

        # 导出所有格式
        json_out = tmp_path / "result.json"
        excel_out = tmp_path / "result.xlsx"

        analyzer.export_json(results, json_out)
        analyzer.export_csv(results, excel_out)

        # 验证所有输出
        assert json_out.exists()
        assert excel_out.exists()

        # 重新加载验证
        with open(json_out, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        assert loaded_json["summary"]["total_patients"] == 2


class TestBoundaryCases:
    """边界情况测试"""

    def test_empty_sbar_fields_csv(self, analyzer: HandoffAnalyzer, tmp_path: Path):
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
        # 空字段的记录会标记为incomplete
        assert len(results["results"]) == 0  # 无有效信号，所以无丢失

    def test_partial_empty_sbar_fields(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试部分为空的SBAR字段 - 核心字段缺失"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,,心电图ST段改变,,
"""
        csv_file = tmp_path / "partial.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 部分为空应能处理（Background和Recommendation为空）
        results = analyzer.analyze(csv_file)
        assert results is not None

    def test_single_step_handoff_chain(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试单环节交班链 - 无法检测丢失"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "single.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        results = analyzer.analyze(csv_file)

        # 单环节不可能有丢失
        assert results["summary"]["total_patients"] == 1
        # 有信号但没有丢失
        assert len(results["results"]) == 0 or all(
            r.get("loss_type") != "CompleteLoss" and r.get("loss_type") != "PartialLoss"
            for r in results["results"]
        )

    def test_multi_patient_batch_analysis(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试多患者批量分析"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
P002,2026-03-15 09:00,呼吸科,王五,护士长,患者发热,肺炎史,肺部浸润,抗感染治疗,体温38.5℃
P002,2026-03-15 10:00,呼吸科,赵六,责任护士,患者仍发热,肺炎史,感染未控制,加强抗感染,无
P003,2026-03-15 11:00,消化科,孙七,护士长,患者腹痛,胃炎史,腹部压痛,解痉止痛,血压正常
"""
        csv_file = tmp_path / "multi.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        results = analyzer.analyze(csv_file)

        assert results["summary"]["total_patients"] == 3
        patient_ids = [ps["patient_id"] for ps in results["patient_summaries"]]
        assert "P001" in patient_ids
        assert "P002" in patient_ids
        assert "P003" in patient_ids


class TestDataFormatEdgeCases:
    """数据格式边界情况测试"""

    def test_csv_special_characters(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试CSV特殊字符：引号、逗号、换行"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,"患者胸闷，含'单引号'和""双引号"",及,逗号",冠心病史「注释」,"心电图ST段,改变+测试",密切观察,"血压140/90mmHg,心率80"
"""
        csv_file = tmp_path / "special.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 应该能正常解析，不抛出异常
        results = analyzer.analyze(csv_file)
        assert results is not None
        assert results["summary"]["total_patients"] == 1

    def test_json_special_characters(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试JSON特殊字符和Unicode"""
        json_data = [
            {
                "PatientID": "P100",
                "Datetime": "2026-03-15 14:00",
                "Dept": "心内科",
                "Nurse": "张三",
                "Role": "护士长",
                "Situation": "患者\"胸闷\"，含'special'字符",
                "Background": "冠心病史「注释」",
                "Assessment": "心电图ST段\n换行测试",
                "Recommendation": "密切观察\r\n带回车",
                "PrecedingSignal": "血压140/90mmHg"
            }
        ]
        json_file = tmp_path / "special.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False)

        results = analyzer.analyze(json_file)
        assert results is not None

    def test_json_nested_data_field(self, analyzer: HandoffAnalyzer, nested_json_file: Path):
        """测试嵌套JSON格式（data字段）"""
        results = analyzer.analyze(nested_json_file)
        assert results is not None
        assert results["summary"]["total_patients"] == 1

    def test_json_unicode_content(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试JSON中文Unicode内容"""
        json_data = [
            {
                "PatientID": "P100",
                "Datetime": "2026-03-15 14:00:00",
                "Dept": "心内科",
                "Nurse": "张三",
                "Role": "护士长",
                "Situation": "患者胸闷2小时",
                "Background": "冠心病史3年，高血压史5年，糖尿病史2年",
                "Assessment": "心电图ST段改变，心率80次/分，血压140/90mmHg",
                "Recommendation": "密切观察心电图变化，准备硝酸甘油，随时准备抢救",
                "PrecedingSignal": "无"
            }
        ]
        json_file = tmp_path / "unicode.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)

        results = analyzer.analyze(json_file)
        assert results is not None

    def test_excel_multi_sheet(self, analyzer: HandoffAnalyzer, sample_xlsx_file: Path):
        """测试Excel多Sheet文件读取"""
        results = analyzer.analyze(sample_xlsx_file)
        assert results is not None
        assert results["summary"]["total_patients"] >= 1

    def test_csv_utf8_bom(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试带BOM的UTF-8 CSV文件"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "bom.csv"
        # 写入带BOM的UTF-8
        with open(csv_file, "w", encoding="utf-8-sig") as f:
            f.write(csv_content)

        results = analyzer.analyze(csv_file)
        assert results is not None

    def test_csv_different_line_endings(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试不同换行符（CRLF/LF）"""
        csv_content = "PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal\r\n"
        csv_content += "P100,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg\r\n"
        csv_file = tmp_path / "crlf.csv"
        csv_file.write_bytes(csv_content.encode("utf-8"))

        results = analyzer.analyze(csv_file)
        assert results is not None


class TestBatchProcessing:
    """批量处理测试"""

    def test_batch_analyze_directory(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试批量分析目录"""
        # 创建多个测试文件
        csv1_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
"""
        csv1 = tmp_path / "file1.csv"
        csv1.write_text(csv1_content, encoding="utf-8")

        csv2_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P002,2026-03-15 09:00,呼吸科,王五,护士长,患者发热,肺炎史,肺部浸润,抗感染治疗,体温38.5℃
P002,2026-03-15 10:00,呼吸科,赵六,责任护士,患者仍发热,肺炎史,感染未控制,加强抗感染,无
"""
        csv2 = tmp_path / "file2.csv"
        csv2.write_text(csv2_content, encoding="utf-8")

        # 批量分析
        results = analyzer.batch_analyze(tmp_path)

        # 验证
        assert "file1.csv" in results
        assert "file2.csv" in results
        assert results["file1.csv"]["summary"]["total_patients"] == 1
        assert results["file2.csv"]["summary"]["total_patients"] == 1

    def test_batch_analyze_with_mixed_formats(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试混合格式批量分析（CSV + JSON）"""
        # CSV文件
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "data.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # JSON文件
        json_data = [
            {
                "PatientID": "P002",
                "Datetime": "2026-03-15 14:00",
                "Dept": "消化科",
                "Nurse": "周八",
                "Role": "护士长",
                "Situation": "患者腹痛",
                "Background": "胃炎史",
                "Assessment": "腹部压痛",
                "Recommendation": "解痉止痛",
                "PrecedingSignal": "无"
            }
        ]
        json_file = tmp_path / "data.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(json_data, f)

        results = analyzer.batch_analyze(tmp_path)

        assert "data.csv" in results
        assert "data.json" in results

    def test_batch_analyze_skips_invalid_files(self, analyzer: HandoffAnalyzer, tmp_path: Path):
        """测试批量分析跳过无效文件"""
        # 有效文件
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "valid.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 无效文件（缺少必需字段）
        invalid_csv = tmp_path / "invalid.csv"
        invalid_csv.write_text("PatientID,Name\nP001,张三\n", encoding="utf-8")

        # 文本文件（不支持）
        txt_file = tmp_path / "readme.txt"
        txt_file.write_text("这是文本文件", encoding="utf-8")

        results = analyzer.batch_analyze(tmp_path)

        # 有效文件应该成功
        assert "valid.csv" in results
        # 无效文件应该有error字段
        assert "invalid.csv" in results
        assert "error" in results["invalid.csv"]
        # .txt文件应被忽略（不在结果中）


class TestDataValidation:
    """数据校验测试"""

    def test_missing_required_fields(self, tmp_path: Path):
        """测试缺少必需字段"""
        csv_content = """PatientID,Datetime,Situation
P001,2026-03-15 07:30,患者胸闷
"""
        csv_file = tmp_path / "missing.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        # 缺少必需字段应抛出异常
        with pytest.raises(ValueError):
            load_and_validate(csv_file)

    def test_empty_file(self, tmp_path: Path):
        """测试空文件"""
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text("", encoding="utf-8")

        with pytest.raises(ValueError):
            load_and_validate(csv_file)

    def test_valid_data_with_optional_fields(self, tmp_path: Path):
        """测试带额外可选字段的有效数据"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal,ExtraField1,ExtraField2
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg,额外信息1,额外信息2
"""
        csv_file = tmp_path / "extra.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        df = load_and_validate(csv_file)
        assert len(df) == 1


class TestAnalyzerStats:
    """分析器统计信息测试"""

    def test_get_stats_after_analysis(self, analyzer: HandoffAnalyzer, sample_csv_file: Path):
        """测试分析后获取统计信息"""
        analyzer.analyze(sample_csv_file)
        stats = analyzer.get_stats()

        assert "parser_stats" in stats
        assert "extractor_stats" in stats
        assert "last_loss_summary" in stats

    def test_stats_reflect_analysis_results(self, analyzer: HandoffAnalyzer, sample_csv_file: Path):
        """测试统计信息反映分析结果"""
        results = analyzer.analyze(sample_csv_file)
        stats = analyzer.get_stats()

        # 验证汇总统计
        summary = results["summary"]
        assert stats["last_loss_summary"]["total"] == summary["total"]


class TestConvenienceFunctions:
    """便捷函数测试"""

    def test_analyze_convenience_function(self, sample_csv_file: Path):
        """测试analyze便捷函数"""
        results = analyze(sample_csv_file)
        assert results is not None
        assert "summary" in results
        assert "results" in results

    def test_batch_analyze_convenience_function(self, tmp_path: Path):
        """测试batch_analyze便捷函数"""
        csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        results = batch_analyze(tmp_path)
        assert isinstance(results, dict)
        assert "test.csv" in results


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
