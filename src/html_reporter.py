"""
HTML报告生成器
使用Jinja2模板生成HTML分析报告
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Set

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    JINJA2_AVAILABLE = True
except ImportError:
    JINJA2_AVAILABLE = False


def get_template_dir() -> Path:
    """获取模板目录路径"""
    return Path(__file__).parent.parent / "templates"


def build_dept_heatmap(results: List[Dict[str, Any]], patient_summaries: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    构建科室×丢失类型热力图数据（含数量和占比）。

    Args:
        results: 分析结果列表
        patient_summaries: 患者级别汇总

    Returns:
        热力图数据 {科室: {丢失类型: {count, percentage}}}
    """
    heatmap: Dict[str, Dict[str, Any]] = {}
    total_losses_by_type: Dict[str, int] = {
        "CompleteLoss": 0,
        "PartialLoss": 0,
        "NormalResolution": 0
    }

    for ps in patient_summaries:
        dept = ps.get("dept", "未知科室")
        if dept not in heatmap:
            heatmap[dept] = {
                "CompleteLoss": {"count": 0, "percentage": 0.0},
                "PartialLoss": {"count": 0, "percentage": 0.0},
                "NormalResolution": {"count": 0, "percentage": 0.0},
                "total": 0
            }

        for result in ps.get("loss_results", []):
            loss_type = result.get("loss_type", "")
            if loss_type in ["CompleteLoss", "PartialLoss", "NormalResolution"]:
                heatmap[dept][loss_type]["count"] += 1
                heatmap[dept]["total"] += 1
                total_losses_by_type[loss_type] += 1

    # 计算百分比
    grand_total = sum(total_losses_by_type.values())
    for dept, data in heatmap.items():
        for loss_type in ["CompleteLoss", "PartialLoss", "NormalResolution"]:
            if grand_total > 0:
                data[loss_type]["percentage"] = round(
                    data[loss_type]["count"] / grand_total * 100, 1
                )

    return heatmap


def build_timelines_by_patient(results: List[Dict[str, Any]], patient_summaries: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    按患者构建信号时间线数据。

    Args:
        results: 分析结果列表
        patient_summaries: 患者级别汇总

    Returns:
        时间线数据 {患者ID: [时间线列表]}
    """
    timelines_by_patient: Dict[str, List[Dict[str, Any]]] = {}

    for ps in patient_summaries:
        patient_id = ps.get("patient_id", "unknown")
        patient_timelines = []

        for result in ps.get("loss_results", []):
            # 构建时间线条目
            timeline_entry = {
                "signal_id": result.get("signal_id", ""),
                "first_seen": result.get("first_seen", ""),
                "last_seen": result.get("last_seen", ""),
                "appeared_in": result.get("appeared_in_records", []),
                "disappeared_after": result.get("disappeared_after_record"),
                "resolution_status": "lost" if result.get("loss_type") in ["CompleteLoss", "PartialLoss"] else
                                     "resolved" if result.get("loss_type") == "NormalResolution" else "active"
            }
            patient_timelines.append(timeline_entry)

        if patient_timelines:
            timelines_by_patient[patient_id] = patient_timelines

    return timelines_by_patient


def build_handoff_sbar_timeline(patient_summaries: List[Dict[str, Any]], results: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    构建横向SBAR时间线数据。

    横向展示每个患者的交班链，S→B→A→R各环节，消失信号用红色标记。

    Args:
        patient_summaries: 患者级别汇总
        results: 分析结果列表

    Returns:
        SBAR时间线数据 {患者ID: [{record_idx, datetime, dept, nurse, sbar, lost_signals, lost_signal_ids}, ...]}
    """
    sbar_timeline: Dict[str, List[Dict[str, Any]]] = {}

    for ps in patient_summaries:
        patient_id = ps.get("patient_id", "unknown")
        loss_results = ps.get("loss_results", [])

        # 构建丢失信号ID集合
        lost_signal_ids: Set[str] = set()
        for result in loss_results:
            if result.get("loss_type") in ["CompleteLoss", "PartialLoss"]:
                lost_signal_ids.add(result.get("signal_id", ""))

        # 获取该患者的所有记录（从results中查找或从原始数据构建）
        # results中的每条记录包含handoff_record和signals
        patient_records: Dict[int, Dict[str, Any]] = {}

        for result in results:
            record = result.get("handoff_record", {})
            record_idx = result.get("record_index", -1)
            if record.get("PatientID") == patient_id and record_idx >= 0:
                patient_records[record_idx] = {
                    "datetime": record.get("Datetime", ""),
                    "dept": record.get("Dept", ""),
                    "nurse": record.get("Nurse", ""),
                    "sbar": {
                        "S": record.get("Situation", ""),
                        "B": record.get("Background", ""),
                        "A": record.get("Assessment", ""),
                        "R": record.get("Recommendation", ""),
                    },
                    "signals": result.get("signals", []),
                }

        # 也从raw_handoffs构建（如果有）
        raw_handoffs = results.get("raw_handoffs", []) if isinstance(results, dict) else []
        for idx, record in enumerate(raw_handoffs):
            if record.get("PatientID") == patient_id and idx not in patient_records:
                patient_records[idx] = {
                    "datetime": record.get("Datetime", ""),
                    "dept": record.get("Dept", ""),
                    "nurse": record.get("Nurse", ""),
                    "sbar": {
                        "S": record.get("Situation", ""),
                        "B": record.get("Background", ""),
                        "A": record.get("Assessment", ""),
                        "R": record.get("Recommendation", ""),
                    },
                    "signals": record.get("signals", []),
                }

        # 构建时间线列表（按record_idx排序）
        timeline_list = []
        for record_idx in sorted(patient_records.keys()):
            rec = patient_records[record_idx]

            # 标记在该记录中出现的丢失信号
            record_lost_signals = []
            for sig in rec.get("signals", []):
                sig_id = sig.get("signal_id", sig.get("id", ""))
                if sig_id in lost_signal_ids:
                    record_lost_signals.append({
                        "signal_id": sig_id,
                        "signal_type": sig.get("type", ""),
                        "signal_value": sig.get("value", ""),
                        "section": sig.get("section", ""),
                    })

            timeline_list.append({
                "record_idx": record_idx,
                "datetime": rec.get("datetime", ""),
                "dept": rec.get("dept", ""),
                "nurse": rec.get("nurse", ""),
                "sbar": rec.get("sbar", {"S": "", "B": "", "A": "", "R": ""}),
                "signals": rec.get("signals", []),
                "lost_signals": record_lost_signals,
                "lost_signal_ids": [s.get("signal_id", "") for s in record_lost_signals],
            })

        if timeline_list:
            sbar_timeline[patient_id] = timeline_list

    return sbar_timeline


def generate_html_report(
    results: Dict[str, Any],
    output_path: str,
    title: str = "护理交班信息丢失检测报告"
) -> None:
    """
    生成HTML分析报告。

    Args:
        results: analyze_handoffs() 返回的分析结果
        output_path: 输出HTML文件路径
        title: 报告标题

    Raises:
        ImportError: 当 jinja2 库未安装时
        FileNotFoundError: 当模板文件不存在时
    """
    if not JINJA2_AVAILABLE:
        raise ImportError(
            "生成HTML报告需要 jinja2 库，请运行: pip install jinja2"
        )

    template_dir = get_template_dir()
    if not template_dir.exists():
        raise FileNotFoundError(f"模板目录不存在: {template_dir}")

    # 初始化Jinja2环境
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(['html', 'xml'])
    )

    # 注册自定义过滤器
    def default(value, default_value=None):
        return value if value is not None else default_value

    env.filters['default'] = default

    # 加载模板
    template = env.get_template("report.html")

    # 提取数据
    summary = results.get("summary", {})
    patient_summaries = results.get("patient_summaries", [])
    all_results = results.get("results", [])

    # 构建热力图数据
    dept_heatmap = build_dept_heatmap(all_results, patient_summaries)

    # 构建时间线数据
    timelines_by_patient = build_timelines_by_patient(all_results, patient_summaries)

    # 构建横向SBAR时间线数据
    handoff_sbar_timeline = build_handoff_sbar_timeline(patient_summaries, all_results)

    # 渲染模板
    html_content = template.render(
        title=title,
        generation_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        summary=summary,
        patient_summaries=patient_summaries,
        dept_heatmap=dept_heatmap,
        timelines_by_patient=timelines_by_patient,
        handoff_sbar_timeline=handoff_sbar_timeline
    )

    # 写入文件
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)


def generate_html_report_string(
    results: Dict[str, Any],
    title: str = "护理交班信息丢失检测报告"
) -> str:
    """
    生成HTML报告并返回字符串（不写入文件）。

    Args:
        results: analyze_handoffs() 返回的分析结果
        title: 报告标题

    Returns:
        HTML内容字符串
    """
    if not JINJA2_AVAILABLE:
        raise ImportError(
            "生成HTML报告需要 jinja2 库，请运行: pip install jinja2"
        )

    template_dir = get_template_dir()

    # 初始化Jinja2环境
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(['html', 'xml'])
    )

    # 注册自定义过滤器
    def default(value, default_value=None):
        return value if value is not None else default_value

    env.filters['default'] = default

    # 加载模板
    template = env.get_template("report.html")

    # 提取数据
    summary = results.get("summary", {})
    patient_summaries = results.get("patient_summaries", [])
    all_results = results.get("results", [])

    # 构建热力图数据
    dept_heatmap = build_dept_heatmap(all_results, patient_summaries)

    # 构建时间线数据
    timelines_by_patient = build_timelines_by_patient(all_results, patient_summaries)

    # 构建横向SBAR时间线数据
    handoff_sbar_timeline = build_handoff_sbar_timeline(patient_summaries, all_results)

    # 渲染模板
    html_content = template.render(
        title=title,
        generation_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        summary=summary,
        patient_summaries=patient_summaries,
        dept_heatmap=dept_heatmap,
        timelines_by_patient=timelines_by_patient,
        handoff_sbar_timeline=handoff_sbar_timeline
    )

    return html_content