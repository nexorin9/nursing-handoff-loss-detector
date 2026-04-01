"""
配置管理模块
支持YAML配置文件定义提取规则和丢失判定参数
"""

import yaml
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Union


# 默认配置路径
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "config" / "default.yaml"


def load_config(config_path: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """
    加载YAML配置文件

    Args:
        config_path: 配置文件路径，若为None则使用默认配置

    Returns:
        配置字典
    """
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    return config


def get_signal_keywords(config: Dict[str, Any]) -> Dict[str, List[str]]:
    """
    从配置中获取所有信号类型关键词

    Args:
        config: 配置字典

    Returns:
        按类型组织的关键词字典
    """
    signal_types = config.get("signal_types", {})
    keywords = {}

    for sig_type, categories in signal_types.items():
        keywords[sig_type] = []
        for category, words in categories.items():
            if isinstance(words, list):
                keywords[sig_type].extend(words)

    return keywords


def get_symptom_keywords(config: Dict[str, Any]) -> Dict[str, List[str]]:
    """获取症状关键词"""
    signal_types = config.get("signal_types", {})
    return signal_types.get("symptom", {})


def get_diagnosis_keywords(config: Dict[str, Any]) -> Dict[str, List[str]]:
    """获取诊断关键词"""
    signal_types = config.get("signal_types", {})
    return signal_types.get("diagnosis", {})


def get_action_keywords(config: Dict[str, Any]) -> Dict[str, List[str]]:
    """获取处置关键词"""
    signal_types = config.get("signal_types", {})
    return signal_types.get("action", {})


def get_caution_keywords(config: Dict[str, Any]) -> Dict[str, List[str]]:
    """获取注意事项关键词"""
    signal_types = config.get("signal_types", {})
    return signal_types.get("caution", {})


def get_disappearance_tolerance(config: Dict[str, Any]) -> Dict[str, int]:
    """获取消失容忍时间窗配置"""
    return config.get("disappearance_tolerance", {
        "default": 1,
        "critical_signals": 0,
        "vital_signs": 1
    })


def get_severity_thresholds(config: Dict[str, Any]) -> Dict[str, Any]:
    """获取严重度阈值配置"""
    return config.get("severity_thresholds", {
        "high_risk_keywords": [],
        "medium_risk_keywords": []
    })


def get_high_risk_keywords(config: Dict[str, Any]) -> List[str]:
    """获取高危信号关键词"""
    thresholds = get_severity_thresholds(config)
    return thresholds.get("high_risk_keywords", [])


def get_medium_risk_keywords(config: Dict[str, Any]) -> List[str]:
    """获取中等风险关键词"""
    thresholds = get_severity_thresholds(config)
    return thresholds.get("medium_risk_keywords", [])


def get_dept_mapping(config: Dict[str, Any]) -> Dict[str, str]:
    """获取科室映射表"""
    return config.get("dept_mapping", {})


def map_department(dept: str, config: Dict[str, Any]) -> str:
    """
    标准化科室名称

    Args:
        dept: 原始科室名称
        config: 配置字典

    Returns:
        标准化后的科室名称
    """
    dept_mapping = get_dept_mapping(config)
    return dept_mapping.get(dept, dept)


def get_analysis_options(config: Dict[str, Any]) -> Dict[str, Any]:
    """获取分析选项"""
    return config.get("analysis", {
        "strict_mode": False,
        "include_resolved": False,
        "min_confidence": 0.0,
        "enable_dept_mapping": True
    })


def get_output_options(config: Dict[str, Any]) -> Dict[str, Any]:
    """获取输出选项"""
    return config.get("output", {
        "default_format": "json",
        "default_report_type": "both",
        "use_colors": True
    })


class Config:
    """
    配置管理类

    封装配置加载和访问方法，支持配置合并和默认值
    """

    def __init__(self, config_path: Optional[Union[str, Path]] = None):
        """
        初始化配置

        Args:
            config_path: 配置文件路径，若为None则使用默认配置
        """
        self._config = load_config(config_path)
        self._config_path = config_path

    @property
    def raw(self) -> Dict[str, Any]:
        """获取原始配置字典"""
        return self._config.copy()

    @property
    def signal_keywords(self) -> Dict[str, List[str]]:
        """获取所有信号类型关键词"""
        return get_signal_keywords(self._config)

    @property
    def symptom_keywords(self) -> Dict[str, List[str]]:
        """获取症状关键词"""
        return get_symptom_keywords(self._config)

    @property
    def diagnosis_keywords(self) -> Dict[str, List[str]]:
        """获取诊断关键词"""
        return get_diagnosis_keywords(self._config)

    @property
    def action_keywords(self) -> Dict[str, List[str]]:
        """获取处置关键词"""
        return get_action_keywords(self._config)

    @property
    def caution_keywords(self) -> Dict[str, List[str]]:
        """获取注意事项关键词"""
        return get_caution_keywords(self._config)

    @property
    def disappearance_tolerance(self) -> Dict[str, int]:
        """获取消失容忍时间窗"""
        return get_disappearance_tolerance(self._config)

    @property
    def high_risk_keywords(self) -> List[str]:
        """获取高危信号关键词"""
        return get_high_risk_keywords(self._config)

    @property
    def medium_risk_keywords(self) -> List[str]:
        """获取中等风险关键词"""
        return get_medium_risk_keywords(self._config)

    @property
    def dept_mapping(self) -> Dict[str, str]:
        """获取科室映射表"""
        return get_dept_mapping(self._config)

    @property
    def analysis_options(self) -> Dict[str, Any]:
        """获取分析选项"""
        return get_analysis_options(self._config)

    @property
    def output_options(self) -> Dict[str, Any]:
        """获取输出选项"""
        return get_output_options(self._config)

    def map_department(self, dept: str) -> str:
        """标准化科室名称"""
        return map_department(dept, self._config)

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项"""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value

    def __repr__(self) -> str:
        return f"Config(path={self._config_path})"


def create_default_config() -> Dict[str, Any]:
    """
    创建默认配置（用于生成新的配置文件）

    Returns:
        默认配置字典
    """
    return {
        "signal_types": {
            "symptom": {},
            "diagnosis": {},
            "action": {},
            "caution": {}
        },
        "disappearance_tolerance": {
            "default": 1,
            "critical_signals": 0,
            "vital_signs": 1
        },
        "severity_thresholds": {
            "high_risk_keywords": [],
            "medium_risk_keywords": []
        },
        "dept_mapping": {},
        "analysis": {
            "strict_mode": False,
            "include_resolved": False,
            "min_confidence": 0.0,
            "enable_dept_mapping": True
        },
        "output": {
            "default_format": "json",
            "default_report_type": "both",
            "use_colors": True
        }
    }


def merge_configs(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    合并两个配置字典

    Args:
        base: 基础配置
        override: 覆盖配置

    Returns:
        合并后的配置
    """
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = value
    return result