"""
配置管理模块测试
"""

import pytest
from pathlib import Path
from src.config import (
    load_config,
    get_signal_keywords,
    get_symptom_keywords,
    get_diagnosis_keywords,
    get_action_keywords,
    get_caution_keywords,
    get_disappearance_tolerance,
    get_severity_thresholds,
    get_high_risk_keywords,
    get_medium_risk_keywords,
    get_dept_mapping,
    map_department,
    get_analysis_options,
    Config,
    DEFAULT_CONFIG_PATH,
)


class TestLoadConfig:
    """测试配置加载"""

    def test_load_default_config(self):
        """测试加载默认配置"""
        config = load_config()
        assert config is not None
        assert isinstance(config, dict)

    def test_load_config_from_path(self):
        """测试从指定路径加载配置"""
        config = load_config(DEFAULT_CONFIG_PATH)
        assert config is not None
        assert "signal_types" in config
        assert "disappearance_tolerance" in config

    def test_load_config_file_not_found(self):
        """测试加载不存在的配置文件"""
        with pytest.raises(FileNotFoundError):
            load_config("nonexistent.yaml")


class TestSignalKeywords:
    """测试信号关键词获取"""

    def test_get_signal_keywords(self):
        """测试获取所有信号关键词"""
        config = load_config()
        keywords = get_signal_keywords(config)
        assert "symptom" in keywords
        assert "diagnosis" in keywords
        assert "action" in keywords
        assert "caution" in keywords

    def test_get_symptom_keywords(self):
        """测试获取症状关键词"""
        config = load_config()
        keywords = get_symptom_keywords(config)
        assert isinstance(keywords, dict)
        assert "pain" in keywords
        assert "发热" in keywords["fever"]

    def test_get_diagnosis_keywords(self):
        """测试获取诊断关键词"""
        config = load_config()
        keywords = get_diagnosis_keywords(config)
        assert isinstance(keywords, dict)
        assert "cardiovascular" in keywords

    def test_get_action_keywords(self):
        """测试获取处置关键词"""
        config = load_config()
        keywords = get_action_keywords(config)
        assert isinstance(keywords, dict)
        assert "medication" in keywords

    def test_get_caution_keywords(self):
        """测试获取注意事项关键词"""
        config = load_config()
        keywords = get_caution_keywords(config)
        assert isinstance(keywords, dict)
        assert "allergy" in keywords


class TestDisappearanceTolerance:
    """测试消失容忍时间窗"""

    def test_get_disappearance_tolerance(self):
        """测试获取容忍时间窗配置"""
        config = load_config()
        tolerance = get_disappearance_tolerance(config)
        assert "default" in tolerance
        assert "critical_signals" in tolerance
        assert tolerance["default"] == 1


class TestSeverityThresholds:
    """测试严重度阈值"""

    def test_get_high_risk_keywords(self):
        """测试获取高危关键词"""
        config = load_config()
        keywords = get_high_risk_keywords(config)
        assert isinstance(keywords, list)
        assert "意识障碍" in keywords
        assert "呼吸困难" in keywords

    def test_get_medium_risk_keywords(self):
        """测试获取中等风险关键词"""
        config = load_config()
        keywords = get_medium_risk_keywords(config)
        assert isinstance(keywords, list)
        assert "发热" in keywords


class TestDeptMapping:
    """测试科室映射"""

    def test_get_dept_mapping(self):
        """测试获取科室映射表"""
        config = load_config()
        mapping = get_dept_mapping(config)
        assert isinstance(mapping, dict)
        assert "心内科" in mapping

    def test_map_department(self):
        """测试科室名称标准化"""
        config = load_config()
        assert map_department("心内科", config) == "心血管科"
        assert map_department("未知科室", config) == "未知科室"


class TestAnalysisOptions:
    """测试分析选项"""

    def test_get_analysis_options(self):
        """测试获取分析选项"""
        config = load_config()
        options = get_analysis_options(config)
        assert "strict_mode" in options
        assert "include_resolved" in options
        assert "min_confidence" in options


class TestConfigClass:
    """测试Config类"""

    def test_config_default(self):
        """测试默认配置加载"""
        cfg = Config()
        assert cfg.raw is not None
        assert cfg.signal_keywords is not None

    def test_config_from_path(self):
        """测试从指定路径加载配置"""
        cfg = Config(DEFAULT_CONFIG_PATH)
        assert cfg.raw is not None

    def test_config_properties(self):
        """测试配置属性"""
        cfg = Config()
        assert cfg.symptom_keywords is not None
        assert cfg.diagnosis_keywords is not None
        assert cfg.action_keywords is not None
        assert cfg.caution_keywords is not None
        assert cfg.disappearance_tolerance is not None
        assert cfg.high_risk_keywords is not None
        assert cfg.medium_risk_keywords is not None
        assert cfg.dept_mapping is not None
        assert cfg.analysis_options is not None
        assert cfg.output_options is not None

    def test_config_map_department(self):
        """测试Config类的科室映射"""
        cfg = Config()
        assert cfg.map_department("心内科") == "心血管科"
        assert cfg.map_department("未知科室") == "未知科室"

    def test_config_get(self):
        """测试Config类的get方法"""
        cfg = Config()
        assert cfg.get("signal_types") is not None
        assert cfg.get("nonexistent", "default") == "default"
        assert cfg.get("signal_types.symptom") is not None

    def test_config_repr(self):
        """测试Config类的repr"""
        cfg = Config()
        assert "Config" in repr(cfg)
