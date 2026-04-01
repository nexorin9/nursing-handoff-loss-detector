"""
护理交班信息丢失检测器 - CLI工具
支持 analyze 和 report 两个命令
"""

import sys
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

import click

# 导入项目模块
from src.sbar_parser import SBARParser
from src.signal_extractor import SignalExtractor
from src.signal_tracker import SignalTracker
from src.loss_detector import LossDetector, detect_batch_losses, filter_loss_only


# ANSI 颜色码
class Colors:
    RESET = "\033[0m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GREEN = "\033[92m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"


def color_text(text: str, color: str) -> str:
    """为文本添加颜色（在不支持颜色的环境中会忽略）"""
    return f"{color}{text}{Colors.RESET}"


def console_output(results: Dict[str, Any], verbose: bool = False) -> None:
    """
    统一的控制台输出格式器。

    Args:
        results: 分析结果（含 summary, results, patient_summaries）
        verbose: 是否显示详细信息
    """
    summary = results.get("summary", {})
    patient_summaries = results.get("patient_summaries", [])

    # 打印汇总信息
    print_loss_summary(summary, verbose=verbose)

    # 打印患者级别丢失详情
    print("\n" + "-" * 60)
    print(color_text("📋 患者级别丢失详情", Colors.BOLD))
    print("-" * 60)

    for ps in patient_summaries:
        if ps.get("total_losses", 0) > 0:
            print_patient_detail(ps, verbose=verbose)

    # 如果是 verbose 模式，打印更多细节
    if verbose:
        print_verbose_details(results.get("results", []), patient_summaries)

    # 打印完成提示
    total_losses = summary.get("loss_count", 0)
    total_patients = summary.get("total_patients", 0)
    if total_losses == 0:
        print(f"\n{Colors.GREEN}✅ 分析完成：{total_patients} 名患者均无信息丢失{Colors.RESET}")
    else:
        critical_count = summary.get("by_severity", {}).get("CRITICAL", 0)
        warning_count = summary.get("by_severity", {}).get("WARNING", 0)
        print(f"\n分析完成！")
        print(f"  总丢失: {total_losses} 条", end="")
        if critical_count > 0:
            print(f" {color_text(f'CRITICAL: {critical_count}', Colors.RED)}", end="")
        if warning_count > 0:
            print(f" {color_text(f'WARNING: {warning_count}', Colors.YELLOW)}", end="")
        print()


def load_data(file_path: str) -> List[Dict[str, Any]]:
    """
    加载CSV或JSON格式的交班数据。

    Args:
        file_path: 文件路径

    Returns:
        记录列表
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        import pandas as pd
        df = pd.read_csv(file_path)
        # 转换为字典列表
        records = df.to_dict("records")
        # 处理列名大小写
        normalized_records = []
        for record in records:
            normalized = {}
            for k, v in record.items():
                normalized[k.lower()] = v
            normalized_records.append(normalized)
        return normalized_records
    elif suffix == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        elif isinstance(data, dict) and "records" in data:
            return data["records"]
        else:
            return [data]
    else:
        raise ValueError(f"不支持的文件格式: {suffix}，仅支持 CSV 和 JSON")


def analyze_handoffs(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    分析交班记录，检测信息丢失。

    Args:
        records: 交班记录列表

    Returns:
        分析结果
    """
    # 按患者分组，同时记录科室信息
    patient_records: Dict[str, List[Dict[str, Any]]] = {}
    patient_depts: Dict[str, str] = {}
    for record in records:
        patient_id = record.get("patientid") or record.get("PatientID", "unknown")
        if patient_id not in patient_records:
            patient_records[patient_id] = []
        patient_records[patient_id].append(record)
        # 记录科室（取第一条记录的科室作为患者的科室）
        if patient_id not in patient_depts:
            patient_depts[patient_id] = record.get("dept") or record.get("Dept") or "未知科室"

    # 初始化组件
    sbar_parser = SBARParser()
    signal_extractor = SignalExtractor()
    signal_tracker = SignalTracker()
    loss_detector = LossDetector()

    all_results = []
    patient_summaries = []

    for patient_id, patient_data in patient_records.items():
        # 按时间排序
        sorted_records = sorted(
            patient_data,
            key=lambda r: str(r.get("datetime") or r.get("Datetime") or "")
        )

        # 解析SBAR
        parsed_records = []
        for record in sorted_records:
            parsed = sbar_parser.parse(record)
            # 提取信号
            signals = signal_extractor.extract(parsed)
            parsed["signals"] = [s.__dict__ if hasattr(s, "__dict__") else s for s in signals]
            parsed_records.append(parsed)

        # 构建时间线
        timelines = signal_tracker.build_timeline(patient_id, parsed_records)

        # 检测丢失（同时更新loss_detector的results，供后续汇总使用）
        loss_results = loss_detector.detect_batch(timelines)

        # 按患者汇总
        loss_only = filter_loss_only(loss_results)
        patient_summary = {
            "patient_id": patient_id,
            "dept": patient_depts.get(patient_id, "未知科室"),
            "total_signals": len(timelines),
            "total_losses": len(loss_only),
            "critical_count": sum(1 for r in loss_results if r.severity == "CRITICAL"),
            "warning_count": sum(1 for r in loss_results if r.severity == "WARNING"),
            "loss_results": [r.to_dict() if hasattr(r, "to_dict") else r for r in loss_results]
        }
        patient_summaries.append(patient_summary)
        all_results.extend(loss_results)

    # 全局汇总
    summary = loss_detector.get_loss_summary()
    summary["patients"] = patient_summaries
    summary["total_patients"] = len(patient_records)

    return {
        "summary": summary,
        "results": [r.to_dict() if hasattr(r, "to_dict") else r for r in all_results],
        "patient_summaries": patient_summaries
    }


def print_loss_summary(summary: Dict[str, Any], verbose: bool = False) -> None:
    """打印丢失信息汇总"""
    print("\n" + "=" * 60)
    print(color_text("📊 护理交班信息丢失检测报告", Colors.BOLD + Colors.CYAN))
    print("=" * 60)

    # 基本统计
    print(f"\n总信息点数: {summary.get('total', 0)}")
    print(f"总丢失数: {summary.get('loss_count', 0)}")
    print(f"涉及患者数: {summary.get('total_patients', 0)}")

    # 严重度分布
    print(f"\n{Colors.BOLD}严重度分布:{Colors.RESET}")
    severity_counts = summary.get("by_severity", {})
    for severity in ["CRITICAL", "WARNING", "INFO"]:
        count = severity_counts.get(severity, 0)
        if severity == "CRITICAL":
            color = Colors.RED
        elif severity == "WARNING":
            color = Colors.YELLOW
        else:
            color = Colors.GREEN
        print(f"  {color_text(severity, color)}: {count}")

    # 丢失类型分布
    print(f"\n{Colors.BOLD}丢失类型分布:{Colors.RESET}")
    loss_type_counts = summary.get("by_loss_type", {})
    for loss_type in ["CompleteLoss", "PartialLoss", "NormalResolution", "NoLoss"]:
        count = loss_type_counts.get(loss_type, 0)
        print(f"  {loss_type}: {count}")

    # 信号类型分布
    print(f"\n{Colors.BOLD}信号类型分布:{Colors.RESET}")
    signal_type_counts = summary.get("by_signal_type", {})
    for sig_type, count in signal_type_counts.items():
        print(f"  {sig_type}: {count}")


def print_patient_detail(patient_summary: Dict[str, Any], verbose: bool = False) -> None:
    """打印单个患者的丢失信息"""
    patient_id = patient_summary["patient_id"]
    total_losses = patient_summary["total_losses"]

    if total_losses == 0:
        print(f"\n{Colors.GREEN}✅ 患者 {patient_id}: 无信息丢失{Colors.RESET}")
        return

    print(f"\n{Colors.RED}⚠️ 患者 {patient_id}: 发现 {total_losses} 条信息丢失{Colors.RESET}")

    for result in patient_summary.get("loss_results", []):
        loss_type = result.get("loss_type", "")
        severity = result.get("severity", "")

        if loss_type in ["CompleteLoss", "PartialLoss"]:
            severity_color = Colors.RED if severity == "CRITICAL" else Colors.YELLOW
            print(f"\n  {color_text(f'[{severity}]', severity_color)} {result.get('signal_value', '')}")
            print(f"    类型: {loss_type}")
            print(f"    首次出现: {result.get('first_seen', 'N/A')}")
            print(f"    最后出现: {result.get('last_seen', 'N/A')}")
            if result.get("possible_reason"):
                print(f"    可能原因: {result.get('possible_reason')}")
            if verbose:
                print(f"    信号ID: {result.get('signal_id', '')}")
                print(f"    出现记录: {result.get('appeared_in_records', [])}")


def print_verbose_details(results: List[Any], patient_summaries: List[Dict]) -> None:
    """打印详细信息（verbose模式）"""
    print("\n" + "=" * 60)
    print(color_text("🔍 详细信息（Verbose模式）", Colors.BOLD + Colors.BLUE))
    print("=" * 60)

    for patient_summary in patient_summaries:
        print(f"\n{Colors.BOLD}=== 患者: {patient_summary['patient_id']} ==={Colors.RESET}")
        print(f"总信号数: {patient_summary['total_signals']}")
        print(f"丢失数: {patient_summary['total_losses']}")
        print(f"严重度: CRITICAL={patient_summary['critical_count']}, WARNING={patient_summary['warning_count']}")

        if patient_summary.get('loss_results'):
            print(f"\n详细信息:")
            for r in patient_summary['loss_results']:
                if r.get('loss_type') in ['CompleteLoss', 'PartialLoss']:
                    print(f"  - {r.get('signal_type')}:{r.get('signal_value')} "
                          f"[{r.get('loss_type')}] [{r.get('severity')}]")


# 全局配置对象（用于存储加载的配置）
_config = None


def get_config():
    """获取全局配置对象"""
    global _config
    if _config is None:
        from src.config import Config, DEFAULT_CONFIG_PATH
        _config = Config(DEFAULT_CONFIG_PATH)
    return _config


def set_config(config_path: Optional[str] = None):
    """设置全局配置对象"""
    global _config
    from src.config import Config, DEFAULT_CONFIG_PATH
    if config_path:
        _config = Config(config_path)
    else:
        _config = Config(DEFAULT_CONFIG_PATH)


# CLI命令组
@click.group()
@click.version_option(version="0.1.0", prog_name="护理交班信息丢失检测器")
@click.option("--config", "-c", "config_path", default=None,
              help="配置文件路径（默认为 config/default.yaml）")
def cli(config_path: Optional[str]):
    """
    护理交班信息丢失检测器

    自动检测SBAR护理交班记录链中的信息丢失点，
    标记「消失的信号」（前环节提了、后环节消失且无合理解释），
    生成告警报告，帮助护理部提升交班质量与患者安全。
    """
    set_config(config_path)


@cli.command("analyze")
@click.option("--input", "-i", "input_file", required=True, help="输入CSV或JSON文件路径")
@click.option("--output", "-o", "output_file", default=None, help="输出文件路径（可选）")
@click.option("--format", "-f", "output_format",
              type=click.Choice(["csv", "json", "excel"]),
              default="json", help="输出格式")
@click.option("--export-json", "export_json_file", default=None,
              help="导出分析结果为JSON文件（包含汇总统计、患者级别结果、时间线、科室分布）")
@click.option("--export-excel", "export_excel_file", default=None,
              help="导出分析结果为多Sheet Excel报告（汇总统计/患者明细/科室分布/时间线详情）")
@click.option("--report-type", "-r", "report_type",
              type=click.Choice(["loss", "summary", "both"]),
              default="both", help="报告类型")
@click.option("--verbose", "-v", is_flag=True, help="详细输出模式")
@click.option("--quiet", "-q", is_flag=True, help="静默模式（仅输出关键信息）")
def analyze(input_file: str, output_file: Optional[str], output_format: str,
            export_json_file: Optional[str], export_excel_file: Optional[str],
            report_type: str, verbose: bool, quiet: bool):
    """
    分析交班记录，检测信息丢失。

    示例:
        python -m src.cli analyze -i data/sample_handoffs.csv
        python -m src.cli analyze -i data/sample_handoffs.csv -v
        python -m src.cli analyze -i data/sample_handoffs.csv -o result.json -f json
    """
    try:
        if not quiet:
            click.echo(f"正在加载数据: {input_file}")

        records = load_data(input_file)

        if not quiet:
            click.echo(f"已加载 {len(records)} 条记录")

        if not quiet:
            click.echo("正在进行SBAR解析、信息提取、时间线追踪和丢失检测...")

        results = analyze_handoffs(records)

        # 专门导出JSON（--export-json 参数）
        # 使用 HandoffAnalyzer 获取完整结构（含时间线）
        if export_json_file:
            from src.analyzer import HandoffAnalyzer
            analyzer = HandoffAnalyzer()
            # HandoffAnalyzer.analyze 返回完整结果结构，包含 timelines
            full_results = analyzer.analyze(input_file)
            analyzer.export_json(full_results, export_json_file)
            if not quiet:
                click.echo(color_text(f"✅ JSON结果已导出: {export_json_file}", Colors.GREEN))

        # 导出Excel报告（--export-excel 参数）
        if export_excel_file:
            from src.analyzer import HandoffAnalyzer
            from src.exporter import export_excel
            analyzer = HandoffAnalyzer()
            full_results = analyzer.analyze(input_file)
            export_excel(full_results, export_excel_file)
            if not quiet:
                click.echo(color_text(f"✅ Excel报告已导出: {export_excel_file}", Colors.GREEN))

        # 输出结果
        if output_file:
            if output_format == "json":
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)
            elif output_format == "csv":
                import pandas as pd
                # 将结果转换为DataFrame
                rows = []
                for ps in results.get("patient_summaries", []):
                    for r in ps.get("loss_results", []):
                        if r.get("loss_type") in ["CompleteLoss", "PartialLoss"]:
                            rows.append({
                                "patient_id": ps["patient_id"],
                                "signal_type": r.get("signal_type"),
                                "signal_value": r.get("signal_value"),
                                "loss_type": r.get("loss_type"),
                                "severity": r.get("severity"),
                                "first_seen": r.get("first_seen"),
                                "last_seen": r.get("last_seen"),
                                "possible_reason": r.get("possible_reason")
                            })
                df = pd.DataFrame(rows)
                df.to_csv(output_file, index=False, encoding="utf-8")
            elif output_format == "excel":
                import pandas as pd
                with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
                    # Sheet1: 汇总
                    summary_data = [{
                        "总信息点数": results["summary"].get("total", 0),
                        "总丢失数": results["summary"].get("loss_count", 0),
                        "患者数": results["summary"].get("total_patients", 0),
                        "CRITICAL": results["summary"]["by_severity"].get("CRITICAL", 0),
                        "WARNING": results["summary"]["by_severity"].get("WARNING", 0),
                    }]
                    pd.DataFrame(summary_data).to_excel(writer, sheet_name="汇总", index=False)

                    # Sheet2: 患者级别丢失明细
                    rows = []
                    for ps in results.get("patient_summaries", []):
                        for r in ps.get("loss_results", []):
                            rows.append({
                                "patient_id": ps["patient_id"],
                                **r
                            })
                    if rows:
                        pd.DataFrame(rows).to_excel(writer, sheet_name="丢失明细", index=False)

                # 保存Excel
                writer.close()

            click.echo(f"结果已保存到: {output_file}")
        else:
            # 无输出文件时打印到终端
            summary = results["summary"]

            if report_type in ["summary", "both"]:
                print_loss_summary(summary, verbose=verbose)

            if report_type in ["loss", "both"]:
                if not quiet:
                    print("\n" + "-" * 60)
                    print(color_text("📋 患者级别丢失详情", Colors.BOLD))
                    print("-" * 60)

                for ps in results.get("patient_summaries", []):
                    if ps["total_losses"] > 0:
                        print_patient_detail(ps, verbose=verbose)

            if verbose:
                print_verbose_details(results.get("results", []), results.get("patient_summaries", []))

            if not quiet:
                click.echo(f"\n分析完成！")

    except FileNotFoundError:
        click.echo(color_text(f"错误: 文件不存在 - {input_file}", Colors.RED), err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(color_text(f"错误: {str(e)}", Colors.RED), err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command("report")
@click.option("--input", "-i", "input_file", required=True, help="输入CSV或JSON文件路径")
@click.option("--output", "-o", "output_file", default="report.html", help="输出HTML文件路径")
@click.option("--title", "-t", "report_title", default="护理交班信息丢失检测报告",
              help="报告标题")
@click.option("--verbose", "-v", is_flag=True, help="详细输出模式")
@click.option("--quiet", "-q", is_flag=True, help="静默模式")
def report(input_file: str, output_file: str, report_title: str, verbose: bool, quiet: bool):
    """
    生成HTML分析报告。

    示例:
        python -m src.cli report -i data/sample_handoffs.csv
        python -m src.cli report -i data/sample_handoffs.csv -o my_report.html
    """
    try:
        if not quiet:
            click.echo(f"正在加载数据: {input_file}")

        records = load_data(input_file)

        if not quiet:
            click.echo(f"已加载 {len(records)} 条记录")
            click.echo("正在进行分析...")

        results = analyze_handoffs(records)

        # 生成HTML报告
        from src.html_reporter import generate_html_report
        generate_html_report(results, output_file, report_title)

        if not quiet:
            click.echo(color_text(f"✅ HTML报告已生成: {output_file}", Colors.GREEN))

    except FileNotFoundError:
        click.echo(color_text(f"错误: 文件不存在 - {input_file}", Colors.RED), err=True)
        sys.exit(1)
    except ImportError:
        click.echo(color_text("错误: 生成HTML报告需要 jinja2 库", Colors.RED), err=True)
        click.echo("请安装依赖: pip install jinja2", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(color_text(f"错误: {str(e)}", Colors.RED), err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    cli()