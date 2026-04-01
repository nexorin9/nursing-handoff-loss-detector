"""
数据导入模块测试
"""

import os
import json
import tempfile
import pytest
import pandas as pd
from pathlib import Path

from src.data_loader import (
    load_csv,
    load_json,
    load_excel,
    load_data,
    validate_data,
    load_and_validate,
    load_directory,
    normalize_field_names,
    DataLoader,
    REQUIRED_FIELDS,
)


# 测试数据
SAMPLE_CSV_CONTENT = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张丽,责任护士,胸闷患者,高血压病史8年,心电图示房颤,继续监测心率血压,体温38.1℃
P002,2026-03-15 08:00,呼吸科,刘洋,责任护士,发热患者,慢阻肺病史5年,右肺感染,加大吸氧流量,SpO2 88%
"""

SAMPLE_JSON_CONTENT = [
    {
        "PatientID": "P001",
        "Datetime": "2026-03-15 07:30",
        "Dept": "心内科",
        "Nurse": "张丽",
        "Role": "责任护士",
        "Situation": "胸闷患者",
        "Background": "高血压病史8年",
        "Assessment": "心电图示房颤",
        "Recommendation": "继续监测心率血压",
        "PrecedingSignal": "体温38.1℃"
    },
    {
        "PatientID": "P002",
        "Datetime": "2026-03-15 08:00",
        "Dept": "呼吸科",
        "Nurse": "刘洋",
        "Role": "责任护士",
        "Situation": "发热患者",
        "Background": "慢阻肺病史5年",
        "Assessment": "右肺感染",
        "Recommendation": "加大吸氧流量",
        "PrecedingSignal": "SpO2 88%"
    }
]


class TestNormalizeFieldNames:
    """测试字段名标准化"""

    def test_lowercase_columns(self):
        """测试小列名列名"""
        df = pd.DataFrame(columns=["patientid", "datetime", "dept"])
        result = normalize_field_names(df)
        assert "PatientID" in result.columns
        assert "Datetime" in result.columns
        assert "Dept" in result.columns

    def test_mixed_case_columns(self):
        """测试混大小列名列名"""
        df = pd.DataFrame(columns=["PatientID", "NURSE", "Role"])
        result = normalize_field_names(df)
        assert "PatientID" in result.columns
        assert "Nurse" in result.columns
        assert "Role" in result.columns

    def test_underscore_columns(self):
        """测试下划线列名"""
        df = pd.DataFrame(columns=["patient_id", "preceding_signal"])
        result = normalize_field_names(df)
        assert "PatientID" in result.columns
        assert "PrecedingSignal" in result.columns


class TestLoadCSV:
    """测试CSV加载"""

    def test_load_valid_csv(self):
        """测试加载有效CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(SAMPLE_CSV_CONTENT)
            temp_path = f.name

        try:
            df = load_csv(temp_path)
            assert len(df) == 2
            assert "PatientID" in df.columns
            assert df.iloc[0]["PatientID"] == "P001"
        finally:
            os.unlink(temp_path)

    def test_load_csv_missing_columns(self):
        """测试加载缺少列的CSV"""
        csv_content = """PatientID,Datetime,Situation
P001,2026-03-15,胸闷
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            temp_path = f.name

        try:
            df = load_csv(temp_path)
            validation = validate_data(df)
            assert not validation["is_valid"]
            assert "Background" in validation["missing_fields"]
            assert "Assessment" in validation["missing_fields"]
        finally:
            os.unlink(temp_path)


class TestLoadJSON:
    """测试JSON加载"""

    def test_load_valid_json_array(self):
        """测试加载JSON数组格式"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(SAMPLE_JSON_CONTENT, f, ensure_ascii=False)
            temp_path = f.name

        try:
            df = load_json(temp_path)
            assert len(df) == 2
            assert "PatientID" in df.columns
            assert df.iloc[0]["PatientID"] == "P001"
        finally:
            os.unlink(temp_path)

    def test_load_json_with_data_field(self):
        """测试加载包含data字段的JSON"""
        json_data = {"data": SAMPLE_JSON_CONTENT, "metadata": {"count": 2}}
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(json_data, f, ensure_ascii=False)
            temp_path = f.name

        try:
            df = load_json(temp_path)
            assert len(df) == 2
        finally:
            os.unlink(temp_path)

    def test_load_invalid_json(self):
        """测试加载无效JSON"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("{not valid json}")
            temp_path = f.name

        try:
            with pytest.raises(json.JSONDecodeError):
                load_json(temp_path)
        finally:
            os.unlink(temp_path)


class TestLoadExcel:
    """测试Excel加载"""

    def test_load_valid_excel(self):
        """测试加载有效Excel"""
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as temp_file:
            temp_path = temp_file.name

        try:
            # 创建测试数据
            df = pd.DataFrame(SAMPLE_JSON_CONTENT)
            df.to_excel(temp_path, index=False, engine="openpyxl")

            # 加载
            result = load_excel(temp_path)
            assert len(result) == 2
            assert "PatientID" in result.columns
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestLoadData:
    """测试自动格式识别"""

    def test_load_csv_by_extension(self):
        """测试根据扩展名加载CSV"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(SAMPLE_CSV_CONTENT)
            temp_path = f.name

        try:
            df = load_data(temp_path)
            assert isinstance(df, pd.DataFrame)
        finally:
            os.unlink(temp_path)

    def test_load_json_by_extension(self):
        """测试根据扩展名加载JSON"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(SAMPLE_JSON_CONTENT, f, ensure_ascii=False)
            temp_path = f.name

        try:
            df = load_data(temp_path)
            assert isinstance(df, pd.DataFrame)
        finally:
            os.unlink(temp_path)

    def test_unsupported_extension(self):
        """测试不支持的扩展名"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as f:
            f.write("some data")
            temp_path = f.name

        try:
            with pytest.raises(ValueError) as exc_info:
                load_data(temp_path)
            assert "不支持的文件格式" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_file_not_found(self):
        """测试文件不存在"""
        with pytest.raises(FileNotFoundError):
            load_data("/nonexistent/path/data.csv")


class TestValidateData:
    """测试数据校验"""

    def test_validate_complete_data(self):
        """测试校验完整数据"""
        df = pd.DataFrame(SAMPLE_JSON_CONTENT)
        validation = validate_data(df)
        assert validation["is_valid"]
        assert validation["record_count"] == 2
        assert len(validation["missing_fields"]) == 0

    def test_validate_missing_fields(self):
        """测试校验缺少字段的数据"""
        df = pd.DataFrame({
            "PatientID": ["P001"],
            "Situation": ["胸闷"]
        })
        validation = validate_data(df)
        assert not validation["is_valid"]
        assert "Background" in validation["missing_fields"]
        assert "Assessment" in validation["missing_fields"]

    def test_validate_empty_dataframe(self):
        """测试校验空DataFrame"""
        df = pd.DataFrame()
        validation = validate_data(df)
        assert not validation["is_valid"]
        assert "数据文件为空" in validation["errors"]

    def test_field_stats(self):
        """测试字段统计"""
        df = pd.DataFrame(SAMPLE_JSON_CONTENT)
        validation = validate_data(df)
        assert "PatientID" in validation["field_stats"]
        assert validation["field_stats"]["PatientID"]["null"] == 0


class TestLoadAndValidate:
    """测试加载并校验"""

    def test_load_valid_file(self):
        """测试加载有效文件"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(SAMPLE_CSV_CONTENT)
            temp_path = f.name

        try:
            df = load_and_validate(temp_path)
            assert len(df) == 2
        finally:
            os.unlink(temp_path)

    def test_load_invalid_file_raises(self):
        """测试加载无效文件抛出异常"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("PatientID,Situation\n")  # 缺少必需字段
            temp_path = f.name

        try:
            with pytest.raises(ValueError) as exc_info:
                load_and_validate(temp_path)
            assert "数据校验失败" in str(exc_info.value)
        finally:
            os.unlink(temp_path)


class TestLoadDirectory:
    """测试目录批量加载"""

    def test_load_directory(self):
        """测试加载目录下所有数据文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建CSV文件
            csv_path = os.path.join(tmpdir, "test1.csv")
            with open(csv_path, "w", encoding="utf-8") as f:
                f.write(SAMPLE_CSV_CONTENT)

            # 创建JSON文件
            json_path = os.path.join(tmpdir, "test2.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(SAMPLE_JSON_CONTENT, f, ensure_ascii=False)

            # 加载目录
            results = load_directory(tmpdir)
            assert len(results) == 2
            assert "test1.csv" in results
            assert "test2.json" in results


class TestDataLoader:
    """测试DataLoader类"""

    def test_load_single_file(self):
        """测试加载单个文件"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(SAMPLE_CSV_CONTENT)
            temp_path = f.name

        try:
            loader = DataLoader()
            df = loader.load(temp_path)
            assert len(df) == 2
            assert len(loader.loaded_files) == 1
        finally:
            os.unlink(temp_path)

    def test_load_batch(self):
        """测试批量加载"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建两个CSV文件
            csv1 = os.path.join(tmpdir, "test1.csv")
            csv2 = os.path.join(tmpdir, "test2.csv")

            with open(csv1, "w", encoding="utf-8") as f:
                f.write(SAMPLE_CSV_CONTENT)
            with open(csv2, "w", encoding="utf-8") as f:
                f.write(SAMPLE_CSV_CONTENT)

            loader = DataLoader()
            results = loader.load_batch([csv1, csv2])
            assert len(results) == 2

    def test_strict_mode(self):
        """测试严格模式"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("PatientID,Situation\n")  # 缺少必需字段
            temp_path = f.name

        try:
            loader = DataLoader(strict_mode=True)
            with pytest.raises(ValueError):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_get_stats(self):
        """测试获取统计信息"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(SAMPLE_CSV_CONTENT)
            temp_path = f.name

        try:
            loader = DataLoader()
            loader.load(temp_path)
            stats = loader.get_stats()
            assert stats["files_loaded"] == 1
            assert stats["total_records"] == 2
        finally:
            os.unlink(temp_path)
