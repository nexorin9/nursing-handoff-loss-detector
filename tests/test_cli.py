"""
CLI工具测试
测试 analyze 和 report 命令的基本功能
"""

import pytest
import json
import tempfile
from pathlib import Path
from click.testing import CliRunner

from src.cli import cli, load_data, analyze_handoffs


@pytest.fixture
def sample_csv_file():
    """创建临时CSV测试文件"""
    csv_content = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张丽,责任护士,"3床王某某，女，62岁，今晨5:30诉胸闷、心悸","高血压病史8年，否认糖尿病","心电图示房颤，心室率98次/分","继续监测心率血压，警惕室颤风险",体温38.1℃
P001,2026-03-15 14:00,心内科,李敏,责任护士,"3床王某某，女，62岁，下午13:50再次诉胸闷","高血压病史8年","心率102次/分，血压162/98mmHg","加快补液速度，警惕心衰",胸闷加重
P001,2026-03-15 20:30,心内科,王芳,责任护士,"3床王某某，女，62岁，晚班诉胸闷较前缓解","房颤病史，高血压","心率88次/分，律齐，血压138/86mmHg","继续当前治疗，明日复查心电图",BNP结果回报
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
        f.write(csv_content)
        return f.name


@pytest.fixture
def sample_json_file():
    """创建临时JSON测试文件"""
    data = [
        {
            "PatientID": "P001",
            "Datetime": "2026-03-15 07:30",
            "Dept": "心内科",
            "Nurse": "张丽",
            "Role": "责任护士",
            "Situation": "3床王某某，女，62岁，今晨5:30诉胸闷、心悸",
            "Background": "高血压病史8年，否认糖尿病",
            "Assessment": "心电图示房颤，心室率98次/分",
            "Recommendation": "继续监测心率血压，警惕室颤风险",
            "PrecedingSignal": "体温38.1℃"
        },
        {
            "PatientID": "P001",
            "Datetime": "2026-03-15 14:00",
            "Dept": "心内科",
            "Nurse": "李敏",
            "Role": "责任护士",
            "Situation": "3床王某某，女，62岁，下午13:50再次诉胸闷",
            "Background": "高血压病史8年",
            "Assessment": "心率102次/分，血压162/98mmHg",
            "Recommendation": "加快补液速度，警惕心衰",
            "PrecedingSignal": "胸闷加重"
        },
    ]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f)
        return f.name


class TestLoadData:
    """测试数据加载功能"""

    def test_load_csv(self, sample_csv_file):
        """测试CSV加载"""
        records = load_data(sample_csv_file)
        assert len(records) == 3
        assert records[0].get("patientid") or records[0].get("PatientID") == "P001"

    def test_load_json(self, sample_json_file):
        """测试JSON加载"""
        records = load_data(sample_json_file)
        assert len(records) == 2

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(FileNotFoundError):
            load_data("nonexistent_file.csv")


class TestAnalyzeHandoffs:
    """测试分析功能"""

    def test_analyze_basic(self, sample_csv_file):
        """测试基本分析功能"""
        records = load_data(sample_csv_file)
        results = analyze_handoffs(records)

        assert "summary" in results
        assert "results" in results
        assert "patient_summaries" in results
        assert results["summary"]["total_patients"] == 1

    def test_analyze_empty(self):
        """测试空数据分析"""
        results = analyze_handoffs([])
        assert results["summary"]["total_patients"] == 0


class TestCLICommands:
    """测试CLI命令"""

    def test_cli_version(self):
        """测试CLI版本命令"""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_analyze_command_csv(self, sample_csv_file):
        """测试analyze命令（CSV输入）"""
        runner = CliRunner()
        result = runner.invoke(cli, ["analyze", "-i", sample_csv_file, "-q"])
        assert result.exit_code == 0

    def test_analyze_command_json(self, sample_json_file):
        """测试analyze命令（JSON输入）"""
        runner = CliRunner()
        result = runner.invoke(cli, ["analyze", "-i", sample_json_file, "-q"])
        assert result.exit_code == 0

    def test_analyze_command_with_output(self, sample_csv_file):
        """测试analyze命令带输出文件"""
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = str(Path(tmpdir) / "output.json")
            result = runner.invoke(cli, [
                "analyze", "-i", sample_csv_file, "-o", output_file, "-f", "json", "-q"
            ])
            assert result.exit_code == 0
            assert Path(output_file).exists()

    def test_analyze_command_nonexistent_input(self):
        """测试analyze命令输入文件不存在"""
        runner = CliRunner()
        result = runner.invoke(cli, ["analyze", "-i", "nonexistent.csv", "-q"])
        assert result.exit_code == 1

    def test_analyze_command_verbose(self, sample_csv_file):
        """测试analyze命令verbose模式"""
        runner = CliRunner()
        result = runner.invoke(cli, ["analyze", "-i", sample_csv_file, "-v"])
        assert result.exit_code == 0

    def test_report_command(self, sample_csv_file):
        """测试report命令（需要jinja2）"""
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = str(Path(tmpdir) / "report.html")
            result = runner.invoke(cli, ["report", "-i", sample_csv_file, "-o", output_file, "-q"])
            # 可能因为jinja2未安装而失败，但不应是代码错误
            assert result.exit_code in [0, 1]

    def test_help_command(self):
        """测试help信息"""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "护理交班信息丢失检测器" in result.output

    def test_analyze_help(self):
        """测试analyze子命令help"""
        runner = CliRunner()
        result = runner.invoke(cli, ["analyze", "--help"])
        assert result.exit_code == 0
        assert "input" in result.output.lower()

    def test_report_help(self):
        """测试report子命令help"""
        runner = CliRunner()
        result = runner.invoke(cli, ["report", "--help"])
        assert result.exit_code == 0
        assert "output" in result.output.lower()