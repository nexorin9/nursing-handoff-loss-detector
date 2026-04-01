# 护理交班信息丢失检测器

自动检测 SBAR 护理交班记录链中的信息丢失点，标记「消失的信号」（前环节提了、后环节消失且无合理解释），生成告警报告，帮助护理部提升交班质量与患者安全。

## 项目背景

护理交班是医院安全的关键环节。SBAR（Situation-Background-Assessment-Recommendation）交班模式已被广泛采用，但在实际执行中，信息在交班链中丢失的情况时有发生——前一班次提到的症状或异常，后一班次未跟进，且无合理解释。

本工具自动分析 SBAR 交班记录链，检测「消失的信号」，帮助护理管理者发现交班质量隐患。

## 功能特性

- **SBAR 四字段解析**：自动解析 Situation/Background/Assessment/Recommendation
- **临床信息点提取**：从各字段提取症状、体征、诊断、处置等信息点
- **信息时间线追踪**：构建每个信息点在交班链中的时间线
- **丢失判定引擎**：判定信息是否「丢失」（消失且无合理解释）
- **CLI + HTML 双模式输出**：终端摘要 + 可视化报告
- **科室热力图**：科室×丢失类型分布一目了然
- **Excel/JSON 多格式导出**：便于二次分析和上报

## 安装

```bash
pip install -r requirements.txt
```

## 快速演示

### Windows 用户

双击运行 `demo.bat`，或在天命令行中执行：

```bash
demo.bat
```

### 跨平台演示脚本

```bash
python scripts/run_demo.py
python scripts/run_demo.py --verbose   # 显示详细输出
python scripts/run_demo.py --no-report # 跳过HTML报告
```

演示脚本会自动：
1. 运行终端分析（verbose模式）
2. 生成HTML可视化报告 `demo_report.html`
3. 导出JSON结果 `demo_result.json`

## 使用方法

### 分析单文件

```bash
python -m src.cli analyze data/sample_handoffs.csv --verbose
```

### 生成 HTML 报告

```bash
python -m src.cli report data/sample_handoffs.csv --output report.html
```

### 导出 JSON 结果

```bash
python -m src.cli analyze data/sample_handoffs.csv --export-json output.json
```

### 使用自定义配置

```bash
python -m src.cli analyze data/sample_handoffs.csv --config config/my_config.yaml
```

## 输入文件格式

### CSV 格式

| 字段 | 说明 |
|------|------|
| PatientID | 患者ID |
| Datetime | 交班时间 |
| Dept | 科室 |
| Nurse | 护士姓名 |
| Role | 角色（S/B/A/R） |
| Situation | Situation 字段内容 |
| Background | Background 字段内容 |
| Assessment | Assessment 字段内容 |
| Recommendation | Recommendation 字段内容 |
| PrecedingSignal | 前序环节提到的关键信息 |

### JSON 格式

```json
{
  "patient_id": "P001",
  "datetime": "2024-01-15 08:00",
  "dept": "心内科",
  "nurse": "张三",
  "role": "S",
  "situation": "患者男性，65岁，主诉胸闷气促",
  "background": "有高血压病史3年，否认糖尿病",
  "assessment": "BP 150/95，心率88，律齐",
  "recommendation": "继续监测血压，注意出入量"
}
```

## 输出说明

### 终端输出

- 丢失信息总数
- 科室分布统计
- 严重度分级（INFO/WARNING/CRITICAL）
- 患者级别丢失明细

### HTML 报告

- 汇总卡片（总丢失数、科室数、严重度分布）
- 患者级别丢失明细表
- 科室×丢失类型热力图
- 消失信号时间线

## 典型输出示例

### 终端输出示例（--verbose 模式）

```
$ python -m src.cli analyze data/sample_handoffs.csv --verbose

========================================
  护理交班信息丢失检测报告
========================================

【汇总统计】
总交班记录数: 13
涉及患者数: 5
涉及科室数: 4
检测到信息丢失: 3 处
  - CRITICAL: 1
  - WARNING: 2

【科室分布】
心内科: 1 处丢失
呼吸科: 1 处丢失
神经内科: 1 处丢失

========================================
【患者 P001 - 心内科】丢失明细
========================================
[CRITICAL] 体温38.1℃伴咳嗽
  - 首现环节: 07:30 责任护士 张丽
  - 消失环节: 14:00 责任护士 李敏
  - 可能原因: 未提及，可能遗漏交班

[WARNING] 胸闷加重
  - 首现环节: 14:00 责任护士 李敏
  - 消失环节: 20:30 责任护士 王芳
  - 可能原因: 症状描述不一致（上午加重 vs 较前缓解）

========================================
【患者 P002 - 呼吸科】丢失明细
========================================
[WARNING] SpO2 88%
  - 首现环节: 08:00 责任护士 刘洋
  - 消失环节: 14:30 责任护士 陈静
  - 可能原因: 后续血氧95%覆盖，但未明确说明88%是否已纠正
```

### HTML 报告示例

HTML 报告包含以下可视化内容：

**1. 汇总卡片区**
```
┌─────────────────────────────────────┐
│  总丢失数        科室数      严重度  │
│    3              4         1/2/0   │
│  (CRIT/WARN/INFO)                  │
└─────────────────────────────────────┘
```

**2. 科室×丢失类型热力图**
```
          完全消失  部分消失  处理异常
心内科      ██        ░░        ░░
呼吸科      ░░        ██        ░░
神经内科    ██        ░░        ░░
消化内科    ░░        ░░        ░░
肾内科      ░░        ░░        ░░

（色块深浅表示数量：浅黄→深红）
```

**3. 消失信号时间线（示例：患者 P001）**
```
07:30 S→B→A→R [张丽] ─── ●体温38.1℃ ●胸闷心悸
14:00 S→B→A→R [李敏] ─── ●胸闷加重 ─── ●消失(体温)
20:30 S→B→A→R [王芳] ─── ●胸闷缓解

          ↑                          ↑
       体温消失点                  胸闷描述不一致
```

**4. 患者级别丢失明细表**
| 患者 | 科室 | 丢失信息 | 严重度 | 首现时间 | 消失时间 | 可能原因 |
|------|------|----------|--------|----------|----------|----------|
| P001 | 心内科 | 体温38.1℃伴咳嗽 | CRITICAL | 07:30 | 14:00 | 未提及 |
| P001 | 心内科 | 胸闷加重 | WARNING | 14:00 | 20:30 | 描述不一致 |
| P002 | 呼吸科 | SpO2 88% | WARNING | 08:00 | 14:30 | 未明确纠正说明 |

## 项目结构

```
nursing-handoff-loss-detector/
├── .gitignore
├── README.md
├── buymeacoffee.png
├── requirements.txt
├── demo.bat             # Windows演示脚本
├── scripts/
│   └── run_demo.py      # 跨平台演示脚本
├── src/
│   ├── __init__.py
│   ├── version.py
│   ├── sbar_parser.py      # SBAR解析器
│   ├── signal_extractor.py # 信息点提取器
│   ├── signal_tracker.py   # 时间线追踪器
│   ├── loss_detector.py    # 丢失判定引擎
│   ├── analyzer.py        # 主分析引擎
│   ├── cli.py             # CLI入口
│   ├── html_reporter.py   # HTML报告生成器
│   ├── data_loader.py     # 数据导入模块
│   ├── config.py          # 配置管理
│   └── exporter.py        # 导出模块
├── templates/
│   └── report.html        # HTML模板
├── data/
│   ├── sample_handoffs.csv
│   └── sample_handoffs.json
├── dictionaries/          # 临床信息词典
│   ├── symptoms.txt
│   ├── vital_signs.txt
│   ├── diagnoses.txt
│   └── actions.txt
├── tests/
│   ├── conftest.py
│   └── ...
└── docs/
    ├── usage.md
    ├── file_format.md
    └── config_guide.md
```

## 严重度说明

| 级别 | 说明 |
|------|------|
| INFO | 信息消失但有合理解释（如已处理） |
| WARNING | 信息消失无合理解释，需关注 |
| CRITICAL | 高风险信息（如过敏史、危急值）消失，需立即处理 |

## 适用场景

- 护理部交班质量监控
- 护理安全管理与预警
- 交班流程审计与改进
- 护理教学与培训

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
