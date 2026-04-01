"""
Excel 报告导出模块
将分析结果导出为多 Sheet Excel 报告
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Union


def export_excel(results: Dict[str, Any], output_path: Union[str, Path]) -> None:
    """
    将分析结果导出为多 Sheet Excel 报告。

    Sheet1: 汇总统计
    Sheet2: 患者级别丢失明细
    Sheet3: 科室分布
    Sheet4: 消失信号时间线详情

    Args:
        results: 分析结果（含 summary, results, patient_summaries, timelines）
        output_path: 输出文件路径
    """
    output_path = Path(output_path)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        # ── Sheet1: 汇总统计 ──────────────────────────────────────
        _write_summary_sheet(writer, results)

        # ── Sheet2: 患者级别丢失明细 ──────────────────────────────
        _write_patient_detail_sheet(writer, results)

        # ── Sheet3: 科室分布 ─────────────────────────────────────
        _write_dept_distribution_sheet(writer, results)

        # ── Sheet4: 消失信号时间线详情 ──────────────────────────
        _write_timeline_sheet(writer, results)


def _write_summary_sheet(writer: pd.ExcelWriter, results: Dict[str, Any]) -> None:
    """Sheet1: 汇总统计"""
    summary = results.get("summary", {})

    # 基本统计
    rows = []
    rows.append({"指标": "总信息点数", "数值": summary.get("total", 0)})
    rows.append({"指标": "总丢失数", "数值": summary.get("loss_count", 0)})
    rows.append({"指标": "总患者数", "数值": summary.get("total_patients", 0)})
    rows.append({"指标": "CRITICAL 数", "数值": summary.get("by_severity", {}).get("CRITICAL", 0)})
    rows.append({"指标": "WARNING 数", "数值": summary.get("by_severity", {}).get("WARNING", 0)})
    rows.append({"指标": "INFO 数", "数值": summary.get("by_severity", {}).get("INFO", 0)})

    df_summary = pd.DataFrame(rows)
    df_summary.to_excel(writer, sheet_name="汇总统计", index=False)

    # 严重度分布
    severity_rows = [
        {"严重度": k, "数量": v}
        for k, v in summary.get("by_severity", {}).items()
    ]
    if severity_rows:
        pd.DataFrame(severity_rows).to_excel(
            writer, sheet_name="汇总统计", index=False, startrow=len(rows) + 2
        )

    # 丢失类型分布
    loss_type_rows = [
        {"丢失类型": k, "数量": v}
        for k, v in summary.get("by_loss_type", {}).items()
    ]
    if loss_type_rows:
        start_row = len(rows) + 2 + len(severity_rows) + 3
        pd.DataFrame(loss_type_rows).to_excel(
            writer, sheet_name="汇总统计", index=False, startrow=start_row
        )

    # 信号类型分布
    signal_type_rows = [
        {"信号类型": k, "数量": v}
        for k, v in summary.get("by_signal_type", {}).items()
    ]
    if signal_type_rows:
        start_row = len(rows) + 2 + len(severity_rows) + 3 + len(loss_type_rows) + 3
        pd.DataFrame(signal_type_rows).to_excel(
            writer, sheet_name="汇总统计", index=False, startrow=start_row
        )


def _write_patient_detail_sheet(writer: pd.ExcelWriter, results: Dict[str, Any]) -> None:
    """Sheet2: 患者级别丢失明细"""
    patient_summaries = results.get("patient_summaries", [])

    rows = []
    for ps in patient_summaries:
        for r in ps.get("loss_results", []):
            if r.get("loss_type") in ["CompleteLoss", "PartialLoss"]:
                rows.append({
                    "患者ID": ps["patient_id"],
                    "科室": ps["dept"],
                    "信号类型": r.get("signal_type", ""),
                    "信号值": r.get("signal_value", ""),
                    "丢失类型": r.get("loss_type", ""),
                    "严重度": r.get("severity", ""),
                    "首次出现": r.get("first_seen", ""),
                    "最后出现": r.get("last_seen", ""),
                    "可能原因": r.get("possible_reason", ""),
                })

    if rows:
        df = pd.DataFrame(rows)
    else:
        df = pd.DataFrame(columns=[
            "患者ID", "科室", "信号类型", "信号值", "丢失类型", "严重度",
            "首次出现", "最后出现", "可能原因"
        ])

    df.to_excel(writer, sheet_name="患者丢失明细", index=False)


def _write_dept_distribution_sheet(writer: pd.ExcelWriter, results: Dict[str, Any]) -> None:
    """Sheet3: 科室分布"""
    patient_summaries = results.get("patient_summaries", [])

    # 按科室汇总
    dept_stats: Dict[str, Dict[str, Any]] = {}
    for ps in patient_summaries:
        dept = ps.get("dept", "未知科室")
        if dept not in dept_stats:
            dept_stats[dept] = {
                "科室": dept,
                "患者数": 0,
                "总信号数": 0,
                "总丢失数": 0,
                "CRITICAL": 0,
                "WARNING": 0,
                "CompleteLoss": 0,
                "PartialLoss": 0,
            }
        dept_stats[dept]["患者数"] += 1
        dept_stats[dept]["总信号数"] += ps.get("total_signals", 0)
        dept_stats[dept]["总丢失数"] += ps.get("total_losses", 0)
        dept_stats[dept]["CRITICAL"] += ps.get("critical_count", 0)
        dept_stats[dept]["WARNING"] += ps.get("warning_count", 0)

        for r in ps.get("loss_results", []):
            if r.get("loss_type") in ["CompleteLoss", "PartialLoss"]:
                lt = r.get("loss_type", "")
                if lt in dept_stats[dept]:
                    dept_stats[dept][lt] += 1

    rows = list(dept_stats.values())
    if rows:
        df = pd.DataFrame(rows)
    else:
        df = pd.DataFrame(columns=[
            "科室", "患者数", "总信号数", "总丢失数",
            "CRITICAL", "WARNING", "CompleteLoss", "PartialLoss"
        ])

    df.to_excel(writer, sheet_name="科室分布", index=False)


def _write_timeline_sheet(writer: pd.ExcelWriter, results: Dict[str, Any]) -> None:
    """Sheet4: 消失信号时间线详情"""
    timelines = results.get("timelines", {})

    rows = []
    for patient_id, tls in timelines.items():
        for tl in tls:
            # 只导出已消失的信号
            if tl.get("resolution_status") == "lost":
                original_values = [s.get("value", "") for s in tl.get("original_signals", [])]
                rows.append({
                    "患者ID": patient_id,
                    "信号ID": tl.get("signal_id", ""),
                    "原始表述": " | ".join(original_values),
                    "信号类型": tl.get("signal_id", "").split(":")[0] if tl.get("signal_id") else "",
                    "首次出现": tl.get("first_seen", ""),
                    "最后出现": tl.get("last_seen", ""),
                    "消失后记录索引": tl.get("disappeared_after", ""),
                    "状态": tl.get("resolution_status", ""),
                    "出现记录索引": str(tl.get("appeared_in", [])),
                })

    if rows:
        df = pd.DataFrame(rows)
    else:
        df = pd.DataFrame(columns=[
            "患者ID", "信号ID", "原始表述", "信号类型",
            "首次出现", "最后出现", "消失后记录索引", "状态", "出现记录索引"
        ])

    df.to_excel(writer, sheet_name="消失信号时间线", index=False)