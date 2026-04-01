"""
数据导入模块
支持CSV/JSON/Excel多种输入格式的加载和校验
"""

import os
import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional, Union


# 必需的SBAR字段
REQUIRED_FIELDS = [
    "PatientID",
    "Datetime",
    "Dept",
    "Nurse",
    "Role",
    "Situation",
    "Background",
    "Assessment",
    "Recommendation",
    "PrecedingSignal"
]

# 支持的字段名变体（大小写不敏感）
FIELD_ALIASES = {
    "patientid": "PatientID",
    "patient_id": "PatientID",
    "datetime": "Datetime",
    "date_time": "Datetime",
    "dept": "Dept",
    "department": "Dept",
    "nurse": "Nurse",
    "nurse_name": "Nurse",
    "role": "Role",
    "situation": "Situation",
    "background": "Background",
    "assessment": "Assessment",
    "recommendation": "Recommendation",
    "precedingsignal": "PrecedingSignal",
    "preceding_signal": "PrecedingSignal",
}


def normalize_field_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    标准化DataFrame的列名为大写形式。

    Args:
        df: 原始DataFrame

    Returns:
        列名标准化后的DataFrame
    """
    df = df.copy()
    rename_map = {}
    for col in df.columns:
        col_lower = col.lower().strip()
        if col_lower in FIELD_ALIASES:
            rename_map[col] = FIELD_ALIASES[col_lower]
        elif col != col.strip():
            rename_map[col] = col.strip()
    if rename_map:
        df = df.rename(columns=rename_map)
    return df


def load_csv(file_path: Union[str, Path]) -> pd.DataFrame:
    """
    加载CSV文件。

    Args:
        file_path: CSV文件路径

    Returns:
        DataFrame
    """
    df = pd.read_csv(file_path, encoding="utf-8")
    df = normalize_field_names(df)
    return df


def load_json(file_path: Union[str, Path]) -> pd.DataFrame:
    """
    加载JSON文件。

    支持两种格式：
    1. JSON数组：[{}, {}, ...]
    2. JSON对象包含data字段：{"data": [...]}

    Args:
        file_path: JSON文件路径

    Returns:
        DataFrame
    """
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 支持嵌套的data字段
    if isinstance(data, dict) and "data" in data:
        data = data["data"]

    if not isinstance(data, list):
        raise ValueError(f"JSON文件格式错误：期望数组格式，得到 {type(data)}")

    df = pd.DataFrame(data)
    df = normalize_field_names(df)
    return df


def load_excel(file_path: Union[str, Path], sheet_name: Optional[Union[str, int]] = 0) -> pd.DataFrame:
    """
    加载Excel文件。

    Args:
        file_path: Excel文件路径
        sheet_name: 工作表名称或索引，默认为第一个

    Returns:
        DataFrame
    """
    df = pd.read_excel(file_path, sheet_name=sheet_name, engine="openpyxl")
    df = normalize_field_names(df)
    return df


def load_data(file_path: Union[str, Path]) -> pd.DataFrame:
    """
    自动识别文件格式并加载数据。

    支持格式：
    - .csv: CSV文件
    - .json: JSON文件
    - .xlsx/.xls: Excel文件

    Args:
        file_path: 文件路径

    Returns:
        DataFrame

    Raises:
        ValueError: 不支持的文件格式
        FileNotFoundError: 文件不存在
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    suffix = path.suffix.lower()

    if suffix == ".csv":
        return load_csv(path)
    elif suffix == ".json":
        return load_json(path)
    elif suffix in [".xlsx", ".xls"]:
        return load_excel(path)
    else:
        raise ValueError(
            f"不支持的文件格式: {suffix}。"
            f"支持的格式: .csv, .json, .xlsx, .xls"
        )


def validate_data(df: pd.DataFrame) -> Dict[str, Any]:
    """
    校验数据框的必需字段和数据质量。

    Args:
        df: 待校验的DataFrame

    Returns:
        校验结果字典
        {
            "is_valid": bool,
            "missing_fields": List[str],
            "record_count": int,
            "warnings": List[str],
            "errors": List[str],
            "field_stats": Dict[str, Dict]
        }
    """
    result = {
        "is_valid": True,
        "missing_fields": [],
        "record_count": len(df),
        "warnings": [],
        "errors": [],
        "field_stats": {}
    }

    # 检查必需字段
    actual_fields = set(df.columns)
    required_set = set(REQUIRED_FIELDS)
    missing = required_set - actual_fields

    if missing:
        result["missing_fields"] = list(missing)
        result["errors"].append(f"缺少必需字段: {', '.join(sorted(missing))}")
        result["is_valid"] = False

    # 字段级别统计
    for field in df.columns:
        null_count = df[field].isnull().sum()
        empty_count = 0
        if df[field].dtype == object:
            empty_count = (df[field].astype(str).str.strip() == "").sum()

        total_missing = null_count + empty_count
        result["field_stats"][field] = {
            "total": len(df),
            "null": null_count,
            "empty_string": empty_count,
            "missing_rate": total_missing / len(df) if len(df) > 0 else 0
        }

        # 警告：字段缺失率较高
        if result["field_stats"][field]["missing_rate"] > 0.5:
            result["warnings"].append(
                f"字段 [{field}] 缺失率较高: "
                f"{result['field_stats'][field]['missing_rate']:.1%}"
            )

    # 记录数警告
    if len(df) == 0:
        result["errors"].append("数据文件为空")
        result["is_valid"] = False
    elif len(df) < 3:
        result["warnings"].append(f"记录数较少: {len(df)}条，建议至少3条以上")

    # 校验PatientID唯一性（不要求唯一，但记录同一患者应在一起）
    if "PatientID" in df.columns:
        unique_patients = df["PatientID"].nunique()
        result["warnings"].append(f"共有 {unique_patients} 位患者，{len(df)} 条交班记录")

    return result


def load_and_validate(file_path: Union[str, Path]) -> pd.DataFrame:
    """
    加载并校验数据文件。

    组合load_data和validate_data功能。

    Args:
        file_path: 文件路径

    Returns:
        校验通过的DataFrame

    Raises:
        ValueError: 数据校验失败
    """
    df = load_data(file_path)
    validation = validate_data(df)

    if not validation["is_valid"]:
        error_msg = "数据校验失败:\n"
        for err in validation["errors"]:
            error_msg += f"  - {err}\n"
        raise ValueError(error_msg)

    if validation["warnings"]:
        import warnings
        for warn in validation["warnings"]:
            warnings.warn(warn)

    return df


def load_directory(
    dir_path: Union[str, Path],
    file_patterns: Optional[List[str]] = None
) -> Dict[str, pd.DataFrame]:
    """
    批量加载目录下所有支持格式的文件。

    Args:
        dir_path: 目录路径
        file_patterns: 文件名匹配模式列表，如 ["*.csv", "*.json"]

    Returns:
        文件名到DataFrame的字典
    """
    if file_patterns is None:
        file_patterns = ["*.csv", "*.json", "*.xlsx", "*.xls"]

    dir_path = Path(dir_path)
    if not dir_path.is_dir():
        raise ValueError(f"目录不存在或不是有效目录: {dir_path}")

    results = {}

    for pattern in file_patterns:
        for file_path in dir_path.glob(pattern):
            try:
                df = load_and_validate(file_path)
                results[file_path.name] = df
            except Exception as e:
                # 跳过加载失败的文件，但不影响其他文件
                import warnings
                warnings.warn(f"加载文件 {file_path.name} 失败: {e}")

    return results


class DataLoader:
    """数据加载器类，封装数据加载和校验功能"""

    def __init__(self, strict_mode: bool = False):
        """
        初始化数据加载器。

        Args:
            strict_mode: 严格模式，校验失败时抛出异常
        """
        self.strict_mode = strict_mode
        self.loaded_files: List[str] = []
        self.loaded_dataframes: Dict[str, pd.DataFrame] = {}
        self.validation_results: Dict[str, Dict[str, Any]] = {}

    def load(self, file_path: Union[str, Path]) -> pd.DataFrame:
        """
        加载单个数据文件。

        Args:
            file_path: 文件路径

        Returns:
            DataFrame
        """
        file_path_str = str(file_path)
        df = load_data(file_path)
        validation = validate_data(df)
        self.validation_results[file_path_str] = validation
        if file_path_str not in self.loaded_files:
            self.loaded_files.append(file_path_str)
        self.loaded_dataframes[file_path_str] = df

        if self.strict_mode and not validation["is_valid"]:
            raise ValueError(
                f"数据校验失败: {', '.join(validation['errors'])}"
            )

        return df

    def load_batch(self, file_paths: List[Union[str, Path]]) -> List[pd.DataFrame]:
        """
        批量加载多个数据文件。

        Args:
            file_paths: 文件路径列表

        Returns:
            DataFrame列表
        """
        return [self.load(fp) for fp in file_paths]

    def load_dir(
        self,
        dir_path: Union[str, Path],
        file_patterns: Optional[List[str]] = None
    ) -> Dict[str, pd.DataFrame]:
        """
        批量加载目录下的数据文件。

        Args:
            dir_path: 目录路径
            file_patterns: 文件名匹配模式

        Returns:
            文件名到DataFrame的字典
        """
        return load_directory(dir_path, file_patterns)

    def get_validation_result(self, file_path: Union[str, Path]) -> Optional[Dict[str, Any]]:
        """获取指定文件的校验结果"""
        return self.validation_results.get(str(file_path))

    def get_stats(self) -> Dict[str, Any]:
        """获取加载统计信息"""
        total_records = sum(
            len(df) for df in self.loaded_dataframes.values()
        ) if self.loaded_dataframes else 0

        return {
            "files_loaded": len(self.loaded_files),
            "total_records": total_records,
            "validation_results": self.validation_results
        }
