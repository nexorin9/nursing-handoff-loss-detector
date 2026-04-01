# 护理交班信息丢失检测器 - 使用指南

## 安装

### 环境要求
- Python 3.8+
- pip 包管理器

### 安装步骤

1. 克隆或下载项目
2. 安装依赖：

```bash
cd nursing-handoff-loss-detector
pip install -r requirements.txt
```

或使用 pip 直接安装：

```bash
pip install pandas openpyxl jinja2 click pytest pytest-cov
```

## 快速开始

### 1. 分析交班数据（终端输出）

```bash
python -m src.cli analyze -i data/sample_handoffs.csv
```

### 2. 生成HTML报告

```bash
python -m src.cli report -i data/sample_handoffs.csv
```

### 3. 详细输出模式

```bash
python -m src.cli analyze -i data/sample_handoffs.csv -v
```

## CLI命令详解

本工具提供两个主要命令：`analyze` 和 `report`。

### analyze 命令

分析交班记录，检测信息丢失，结果输出到终端或文件。

```bash
python -m src.cli analyze [OPTIONS]
```

**参数选项：**

| 参数 | 简写 | 类型 | 默认值 | 说明 |
|------|------|------|--------|------|
| --input | -i | 文件路径 | 必需 | 输入CSV或JSON文件路径 |
| --output | -o | 文件路径 | None | 输出文件路径（可选） |
| --format | -f | csv/json/excel | json | 输出格式 |
| --export-json | - | 文件路径 | None | 导出完整JSON结果 |
| --export-excel | - | 文件路径 | None | 导出Excel多Sheet报告 |
| --report-type | -r | loss/summary/both | both | 报告类型 |
| --verbose | -v | 布尔 | False | 详细输出模式 |
| --quiet | -q | 布尔 | False | 静默模式 |
| --config | -c | 文件路径 | None | 配置文件路径 |

**使用示例：**

```bash
# 基础分析（终端输出）
python -m src.cli analyze -i data/sample_handoffs.csv

# 详细输出模式
python -m src.cli analyze -i data/sample_handoffs.csv -v

# 输出到JSON文件
python -m src.cli analyze -i data/sample_handoffs.csv -o result.json -f json

# 导出完整JSON结果（含时间线）
python -m src.cli analyze -i data/sample_handoffs.csv --export-json full_result.json

# 导出Excel多Sheet报告
python -m src.cli analyze -i data/sample_handoffs.csv --export-excel report.xlsx

# 仅显示汇总信息
python -m src.cli analyze -i data/sample_handoffs.csv -r summary

# 仅显示丢失信息
python -m src.cli analyze -i data/sample_handoffs.csv -r loss

# 静默模式（仅关键信息）
python -m src.cli analyze -i data/sample_handoffs.csv -q

# 使用自定义配置
python -m src.cli analyze -i data/sample_handoffs.csv -c config/my_config.yaml

# 使用JSON格式输入
python -m src.cli analyze -i data/sample_handoffs.json
```

### report 命令

生成HTML可视化分析报告。

```bash
python -m src.cli report [OPTIONS]
```

**参数选项：**

| 参数 | 简写 | 类型 | 默认值 | 说明 |
|------|------|------|--------|------|
| --input | -i | 文件路径 | 必需 | 输入CSV或JSON文件路径 |
| --output | -o | 文件路径 | report.html | 输出HTML文件路径 |
| --title | -t | 字符串 | 护理交班信息丢失检测报告 | 报告标题 |
| --verbose | -v | 布尔 | False | 详细输出模式 |
| --quiet | -q | 布尔 | False | 静默模式 |

**使用示例：**

```bash
# 生成默认HTML报告
python -m src.cli report -i data/sample_handoffs.csv

# 自定义输出文件名
python -m src.cli report -i data/sample_handoffs.csv -o my_report.html

# 自定义报告标题
python -m src.cli report -i data/sample_handoffs.csv -t "心内科2024年Q1交班分析报告"

# 静默模式
python -m src.cli report -i data/sample_handoffs.csv -q
```

## 输出说明

### 终端输出

分析完成后，终端会显示：

1. **汇总信息**
   - 总信息点数
   - 总丢失数
   - 涉及患者数
   - 严重度分布（CRITICAL/WARNING/INFO）
   - 丢失类型分布
   - 信号类型分布

2. **患者级别丢失详情**
   - 每个有丢失的患者的信息
   - 丢失类型、首次出现、最后出现、可能原因

### HTML报告

生成的HTML报告包含：

1. **汇总卡片**：关键指标一目了然
2. **科室×丢失类型热力图**：直观展示各科室丢失分布
3. **患者级别丢失明细**：详细列出每个患者的丢失信息
4. **消失信号时间线**：可视化展示信息在交班链中的消失点

## 常见问题

### Q: 支持哪些输入格式？

A: 支持 CSV 和 JSON 两种格式。JSON格式可以是数组，或包含 `records` 字段的对象。

### Q: 如何处理大量数据？

A: 建议使用批量分析：
```bash
# 批量分析目录下所有文件
python -m src.cli analyze -i data/ --batch
```

### Q: 如何自定义丢失检测规则？

A: 通过配置文件自定义：
```bash
python -m src.cli analyze -i data/sample_handoffs.csv -c config/my_config.yaml
```

### Q: 输出结果如何查看？

A: 三种方式：
1. 终端直接查看（默认）
2. JSON文件导出（`--export-json`）
3. HTML可视化报告（`report` 命令）

### Q: 严重度如何判定？

A:
- **CRITICAL**: 关键临床信息（如过敏史、危急值）丢失
- **WARNING**: 非关键但重要的临床信息丢失
- **INFO**: 信息正常消失（如已处理的症状）

## 演示脚本

项目提供了便捷的演示脚本：

**Windows:**
```bash
demo.bat
```

**Linux/macOS:**
```bash
./demo.sh
```

**跨平台:**
```bash
python scripts/run_demo.py
```

## 退出码

| 退出码 | 说明 |
|--------|------|
| 0 | 分析成功完成 |
| 1 | 文件不存在或格式错误 |
| 2 | 配置错误 |
| 3 | 分析过程发生异常 |