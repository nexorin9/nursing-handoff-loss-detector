#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
护理交班信息丢失检测器 - 跨平台演示脚本

使用方法:
    python scripts/run_demo.py
    python scripts/run_demo.py --no-report  # 跳过HTML报告生成
    python scripts/run_demo.py --no-json   # 跳过JSON导出
"""

import argparse
import subprocess
import sys
import os
from pathlib import Path

# 项目根目录（scripts的父目录）
PROJECT_ROOT = Path(__file__).parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "sample_handoffs.csv"


def run_command(cmd: list, description: str) -> bool:
    """运行命令并打印结果"""
    print(f"\n{'=' * 60}")
    print(f"  {description}")
    print('=' * 60)

    try:
        result = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            check=True,
            text=True,
            encoding="utf-8"
        )
        if result.stdout:
            print(result.stdout)
        print(f"\n✅ {description} - 成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ {description} - 失败 (exit code: {e.returncode})")
        if e.stdout:
            print(e.stdout)
        if e.stderr:
            print(e.stderr)
        return False
    except FileNotFoundError:
        print(f"\n❌ Python 命令未找到，请确保已安装 Python")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="护理交班信息丢失检测器 - 演示脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python scripts/run_demo.py              # 运行完整演示
    python scripts/run_demo.py --no-report # 跳过HTML报告
    python scripts/run_demo.py --verbose   # 显示详细输出
        """
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="跳过HTML报告生成"
    )
    parser.add_argument(
        "--no-json",
        action="store_true",
        help="跳过JSON结果导出"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="显示详细输出"
    )
    args = parser.parse_args()

    # 检查数据文件是否存在
    if not DATA_FILE.exists():
        print(f"❌ 错误: 示例数据文件不存在: {DATA_FILE}")
        print("请确保在项目根目录运行此脚本")
        sys.exit(1)

    print(f"""
{'=' * 60}
  护理交班信息丢失检测器 - 演示
{'=' * 60}
项目目录: {PROJECT_ROOT}
数据文件: {DATA_FILE}
""")

    all_success = True

    # Step 1: 运行终端分析
    analyze_cmd = [
        sys.executable, "-m", "src.cli", "analyze",
        "-i", str(DATA_FILE)
    ]
    if args.verbose:
        analyze_cmd.append("--verbose")
    else:
        analyze_cmd.append("--quiet")  # 非verbose模式静默主要输出，只显示汇总

    success = run_command(
        analyze_cmd,
        "Step 1/3: 运行终端分析"
    )
    all_success = all_success and success

    # Step 2: 生成HTML报告
    if not args.no_report:
        html_output = PROJECT_ROOT / "demo_report.html"
        report_cmd = [
            sys.executable, "-m", "src.cli", "report",
            "-i", str(DATA_FILE),
            "-o", str(html_output)
        ]
        if args.verbose:
            report_cmd.append("--verbose")

        success = run_command(
            report_cmd,
            "Step 2/3: 生成HTML可视化报告"
        )
        all_success = all_success and success

        if html_output.exists():
            print(f"   报告已生成: {html_output}")
    else:
        print("\n[跳过] Step 2/3: HTML报告生成（--no-report）")

    # Step 3: 导出JSON结果
    if not args.no_json:
        json_output = PROJECT_ROOT / "demo_result.json"
        export_cmd = [
            sys.executable, "-m", "src.cli", "analyze",
            "-i", str(DATA_FILE),
            "--export-json", str(json_output)
        ]

        success = run_command(
            export_cmd,
            "Step 3/3: 导出JSON结构化结果"
        )
        all_success = all_success and success

        if json_output.exists():
            print(f"   JSON已导出: {json_output}")
    else:
        print("\n[跳过] Step 3/3: JSON导出（--no-json）")

    # 总结
    print(f"""
{'=' * 60}
  演示{'完成' if all_success else '完成（有错误）'}
{'=' * 60}
生成的文件:
  - demo_report.html  (HTML可视化报告)
  - demo_result.json  (JSON结构化结果)

查看HTML报告: 在浏览器中打开 demo_report.html
查看JSON结果: 查看 demo_result.json 内容
""")

    if all_success:
        print("✅ 所有步骤执行成功！")
        sys.exit(0)
    else:
        print("⚠️ 部分步骤执行失败，请检查上述输出")
        sys.exit(1)


if __name__ == "__main__":
    main()
