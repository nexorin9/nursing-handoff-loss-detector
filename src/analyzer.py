"""
护理交班信息丢失检测器 - 主分析引擎
整合SBAR解析、信息提取、追踪、丢失检测为完整分析流程
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import asdict

from src.sbar_parser import SBARParser, parse_sbar_record
from src.signal_extractor import SignalExtractor, ClinicalSignal
from src.signal_tracker import SignalTracker, SignalTimeline
from src.loss_detector import LossDetector, LossDetectionResult, detect_batch_losses, filter_loss_only
from src.data_loader import DataLoader, load_and_validate


class HandoffAnalyzer:
    """
    护理交班信息丢失分析器

    整合完整分析流程：
    1. 加载数据（CSV/JSON/Excel）
    2. SBAR解析
    3. 临床信息点提取
    4. 时间线追踪
    5. 丢失检测
    6. 结果汇总
    """

    def __init__(self, options: Optional[Dict[str, Any]] = None):
        """
        初始化分析器

        Args:
            options: 配置选项
                - strict_mode: 严格模式（bool）
                - include_resolved: 包含已解决的信息（bool）
                - min_confidence: 最小置信度阈值（float）
        """
        self.options = options or {}
        self.strict_mode = self.options.get("strict_mode", False)
        self.include_resolved = self.options.get("include_resolved", False)
        self.min_confidence = self.options.get("min_confidence", 0.0)

        # 初始化组件
        self.sbar_parser = SBARParser(strict_mode=self.strict_mode)
        self.signal_extractor = SignalExtractor()
        self.signal_tracker = SignalTracker()
        self.loss_detector = LossDetector()

        # 分析结果缓存
        self._last_results: Optional[Dict[str, Any]] = None
        self._parsed_records: Dict[str, List[Dict[str, Any]]] = {}
        self._patient_timelines: Dict[str, List[SignalTimeline]] = {}

    def analyze(
        self,
        input_path: Union[str, Path],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        分析单个数据文件

        Args:
            input_path: 输入文件路径（CSV/JSON/Excel）
            options: 运行时选项（会合并到self.options）

        Returns:
            分析结果字典，包含：
            - summary: 全局汇总统计
            - results: 所有丢失检测结果列表
            - patient_summaries: 按患者汇总的结果
            - timelines: 按患者的时间线
        """
        # 合并选项
        if options:
            merged_options = {**self.options, **options}
        else:
            merged_options = self.options

        # 加载并校验数据
        df = load_and_validate(input_path)
        records = self._df_to_records(df)

        # 执行分析
        results = self._analyze_records(records)

        # 缓存结果
        self._last_results = results

        return results

    def batch_analyze(
        self,
        dir_path: Union[str, Path],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Dict[str, Any]]:
        """
        批量分析目录下所有数据文件

        Args:
            dir_path: 目录路径
            options: 运行时选项

        Returns:
            文件名到分析结果的字典
        """
        dir_path = Path(dir_path)
        if not dir_path.is_dir():
            raise ValueError(f"目录不存在或不是有效目录: {dir_path}")

        # 支持的文件格式
        file_patterns = ["*.csv", "*.json", "*.xlsx", "*.xls"]

        results_by_file = {}
        for pattern in file_patterns:
            for file_path in dir_path.glob(pattern):
                try:
                    results = self.analyze(file_path, options)
                    results_by_file[file_path.name] = results
                except Exception as e:
                    # 记录失败的文件
                    results_by_file[file_path.name] = {
                        "error": str(e),
                        "file": str(file_path)
                    }

        return results_by_file

    def _df_to_records(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """将DataFrame转换为记录列表"""
        records = []
        for _, row in df.iterrows():
            record = {}
            for col in df.columns:
                record[col] = row[col]
            records.append(record)
        return records

    def _analyze_records(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        执行完整分析流程

        Args:
            records: 记录列表

        Returns:
            分析结果
        """
        # 按患者分组，同时记录科室信息
        patient_records: Dict[str, List[Dict[str, Any]]] = {}
        patient_depts: Dict[str, str] = {}
        for record in records:
            patient_id = record.get("PatientID") or record.get("patientid") or record.get("patient_id", "unknown")
            if patient_id not in patient_records:
                patient_records[patient_id] = []
            patient_records[patient_id].append(record)
            # 记录科室（取第一条记录的科室）
            if patient_id not in patient_depts:
                patient_depts[patient_id] = (
                    record.get("Dept") or record.get("dept") or "未知科室"
                )

        all_results: List[LossDetectionResult] = []
        patient_summaries: List[Dict[str, Any]] = []
        all_timelines: Dict[str, List[SignalTimeline]] = {}

        for patient_id, patient_data in patient_records.items():
            # 按时间排序
            sorted_records = sorted(
                patient_data,
                key=lambda r: str(r.get("Datetime") or r.get("datetime") or r.get("DateTime") or "")
            )

            # 存储解析后的记录
            parsed_records = self._parse_and_extract(patient_id, sorted_records)

            # 构建时间线
            timelines = self.signal_tracker.build_timeline(patient_id, parsed_records)
            all_timelines[patient_id] = timelines

            # 检测丢失
            loss_results = self.loss_detector.detect_batch(timelines)

            # 过滤结果
            if not self.include_resolved:
                loss_results = filter_loss_only(loss_results)

            # 按患者汇总
            loss_only = [r for r in loss_results if r.loss_type in ["CompleteLoss", "PartialLoss"]]
            patient_summary = {
                "patient_id": patient_id,
                "dept": patient_depts.get(patient_id, "未知科室"),
                "total_signals": len(timelines),
                "total_losses": len(loss_only),
                "critical_count": sum(1 for r in loss_results if r.severity == "CRITICAL"),
                "warning_count": sum(1 for r in loss_results if r.severity == "WARNING"),
                "info_count": sum(1 for r in loss_results if r.severity == "INFO"),
                "loss_results": [r.to_dict() if hasattr(r, "to_dict") else r for r in loss_results],
                "timelines": [tl.to_dict() for tl in timelines]
            }
            patient_summaries.append(patient_summary)
            all_results.extend(loss_results)

        # 全局汇总
        summary = self.loss_detector.get_loss_summary()
        summary["patients"] = patient_summaries
        summary["total_patients"] = len(patient_records)

        return {
            "summary": summary,
            "results": [r.to_dict() if hasattr(r, "to_dict") else r for r in all_results],
            "patient_summaries": patient_summaries,
            "timelines": {pid: [tl.to_dict() for tl in tls] for pid, tls in all_timelines.items()}
        }

    def _parse_and_extract(
        self,
        patient_id: str,
        records: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        解析SBAR并提取信号

        Args:
            patient_id: 患者ID
            records: 排序后的记录列表

        Returns:
            解析并提取信号后的记录列表
        """
        parsed_records = []

        for idx, record in enumerate(records):
            # 解析SBAR
            parsed = self.sbar_parser.parse(record)

            # 提取临床信息点
            signals = self.signal_extractor.extract(parsed)

            # 转换为可序列化格式并添加元数据
            signal_dicts = []
            for sig in signals:
                if isinstance(sig, ClinicalSignal):
                    sig_dict = asdict(sig)
                else:
                    sig_dict = sig

                # 过滤低置信度
                if sig_dict.get("confidence", 1.0) >= self.min_confidence:
                    signal_dicts.append(sig_dict)

            parsed["signals"] = signal_dicts
            parsed["record_index"] = idx
            parsed["patient_id"] = patient_id
            parsed_records.append(parsed)

        # 缓存解析结果
        self._parsed_records[patient_id] = parsed_records

        return parsed_records

    def export_json(
        self,
        results: Dict[str, Any],
        output_path: Union[str, Path]
    ) -> None:
        """
        导出分析结果为JSON

        Args:
            results: 分析结果
            output_path: 输出文件路径
        """
        output_path = Path(output_path)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

    def export_csv(
        self,
        results: Dict[str, Any],
        output_path: Union[str, Path]
    ) -> None:
        """
        导出丢失信息为CSV

        Args:
            results: 分析结果
            output_path: 输出文件路径
        """
        rows = []
        for ps in results.get("patient_summaries", []):
            for r in ps.get("loss_results", []):
                if r.get("loss_type") in ["CompleteLoss", "PartialLoss"]:
                    rows.append({
                        "patient_id": ps["patient_id"],
                        "dept": ps["dept"],
                        "signal_type": r.get("signal_type"),
                        "signal_value": r.get("signal_value"),
                        "loss_type": r.get("loss_type"),
                        "severity": r.get("severity"),
                        "first_seen": r.get("first_seen"),
                        "last_seen": r.get("last_seen"),
                        "possible_reason": r.get("possible_reason")
                    })

        df = pd.DataFrame(rows)
        df.to_csv(output_path, index=False, encoding="utf-8")

    def get_last_results(self) -> Optional[Dict[str, Any]]:
        """获取上次分析结果"""
        return self._last_results

    def get_patient_timelines(self, patient_id: str) -> List[Dict[str, Any]]:
        """获取指定患者的时间线"""
        timelines = self._patient_timelines.get(patient_id, [])
        return [tl.to_dict() for tl in timelines]

    def get_stats(self) -> Dict[str, Any]:
        """获取分析统计信息"""
        return {
            "parser_stats": self.sbar_parser.get_stats(),
            "extractor_stats": self.signal_extractor.get_stats(),
            "last_loss_summary": self.loss_detector.get_loss_summary()
        }


def analyze(
    input_path: Union[str, Path],
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    便捷函数：分析单个数据文件

    Args:
        input_path: 输入文件路径
        options: 配置选项

    Returns:
        分析结果
    """
    analyzer = HandoffAnalyzer(options)
    return analyzer.analyze(input_path)


def batch_analyze(
    dir_path: Union[str, Path],
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Dict[str, Any]]:
    """
    便捷函数：批量分析目录下的所有数据文件

    Args:
        dir_path: 目录路径
        options: 配置选项

    Returns:
        文件名到分析结果的字典
    """
    analyzer = HandoffAnalyzer(options)
    return analyzer.batch_analyze(dir_path)