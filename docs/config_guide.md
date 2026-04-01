# 配置项说明

## 配置文件格式

配置文件采用 YAML 格式，默认路径为 `config/default.yaml`。

## 完整配置示例

```yaml
# 护理交班信息丢失检测器 - 默认配置

# 信号提取配置
signal_extraction:
  # 生命体征关键词
  vital_signs:
    - 血压
    - 心率
    - 体温
    - 呼吸
    - 血氧
    - 血糖
    - 体重
    - 尿量

  # 症状关键词
  symptoms:
    - 胸闷
    - 胸痛
    - 头晕
    - 头痛
    - 恶心
    - 呕吐
    - 腹痛
    - 呼吸困难
    - 失眠
    - 焦虑

  # 诊断关键词
  diagnoses:
    - 高血压
    - 糖尿病
    - 冠心病
    - 心衰
    - 肺炎
    - 慢阻肺
    - 脑梗
    - 肾功能不全

  # 处置措施关键词
  actions:
    - 吸氧
    - 输液
    - 用药
    - 监测
    - 检查
    - 手术
    - 换药
    - 导尿
    - 灌肠
    - 透析

  # 注意事项关键词
  cautions:
    - 防跌倒
    - 防压疮
    - 防坠床
    - 禁食
    - 卧床
    - 制动
    - 隔离

# 丢失检测配置
loss_detection:
  # 消失容忍时间窗（小时）
  # 信息在此时间窗口内消失视为可疑
  time_window_hours: 8

  # 严重度阈值
  severity_thresholds:
    # 完全消失的关键信息判定为CRITICAL
    critical_signals:
      - 过敏史
      - 危急值
      - 传染病
      - 自杀风险
      - 跌倒风险

    # 部分消失的重要信息判定为WARNING
    warning_signals:
      - 既往病史
      - 用药史
      - 特殊检查结果

  # 正常消失的解释类型
  normal_resolution:
    - 已处理
    - 医嘱已开
    - 已完成
    - 症状缓解
    - 检查正常

# 科室配置
departments:
  # 科室映射表（统一科室名称）
  mapping:
    心内科: 心血管内科
    呼内: 呼吸内科
    神内: 神经内科
    消化: 消化内科
    普外: 普通外科
    骨科: 骨外科

  # 科室分组
  groups:
    内科:
      - 心血管内科
      - 呼吸内科
      - 神经内科
      - 消化内科
      - 内分泌科
    外科:
      - 普通外科
      - 骨外科
      - 神经外科
      - 泌尿外科
    特殊科室:
      - ICU
      - 急诊科
      - 手术室

# 报告配置
reporting:
  # HTML报告标题
  report_title: 护理交班信息丢失检测报告

  # 报告语言
  language: zh_CN

  # 严重度颜色配置
  severity_colors:
    CRITICAL: "#dc3545"
    WARNING: "#ffc107"
    INFO: "#28a745"

  # 热力图配色方案
  heatmap:
    low: "#28a745"
    medium: "#ffc107"
    high: "#dc3545"

# 输出配置
output:
  # 默认输出格式
  default_format: json

  # JSON导出配置
  json:
    indent: 2
    ensure_ascii: false

  # CSV导出配置
  csv:
    encoding: utf-8
    include_header: true

  # Excel导出配置
  excel:
    engine: openpyxl
    sheet_names:
      - 汇总
      - 丢失明细
      - 科室分布
      - 时间线详情
```

## 配置项详解

### signal_extraction

信号提取相关的关键词配置。

| 配置项 | 类型 | 说明 |
|--------|------|------|
| vital_signs | 列表 | 生命体征关键词，用于识别体征类信息 |
| symptoms | 列表 | 症状关键词，用于识别症状类信息 |
| diagnoses | 列表 | 诊断关键词，用于识别诊断类信息 |
| actions | 列表 | 处置措施关键词，用于识别处置类信息 |
| cautions | 列表 | 注意事项关键词，用于识别警示类信息 |

**扩展建议：**

可根据医院实际情况添加更多关键词，例如：

```yaml
signal_extraction:
  vital_signs:
    - 血压
    - 心率
    - 体温
    - 呼吸
    - 血氧
    - 血糖
    - 体重
    - 尿量
    - 中心静脉压
    - 颅内压
```

### loss_detection

丢失检测的核心参数配置。

| 配置项 | 类型 | 说明 |
|--------|------|------|
| time_window_hours | 整数 | 信息消失容忍时间窗口（小时） |
| severity_thresholds.critical_signals | 列表 | 判定为CRITICAL的关键信号 |
| severity_thresholds.warning_signals | 列表 | 判定为WARNING的重要信号 |
| normal_resolution | 列表 | 视为正常消失的解释关键词 |

**时间窗口说明：**

信息在`time_window_hours`小时内消失才可能被判定为"丢失"。超过此时限消失的，可能有合理原因（如班次间隔较长）。

### departments

科室相关的配置。

| 配置项 | 类型 | 说明 |
|--------|------|------|
| mapping | 对象 | 科室名称映射表，统一不同写法的科室名 |
| groups | 对象 | 科室分组，用于分类统计 |

**科室映射示例：**

```yaml
departments:
  mapping:
    心内科: 心血管内科
    呼内: 呼吸内科
    神内: 神经内科
    消化: 消化内科
    普外: 普通外科
    骨科: 骨外科
    ICU: 重症医学科
    急诊: 急诊科
```

### reporting

报告生成相关的配置。

| 配置项 | 类型 | 说明 |
|--------|------|------|
| report_title | 字符串 | HTML报告默认标题 |
| language | 字符串 | 报告语言（zh_CN/en） |
| severity_colors | 对象 | 严重度对应的显示颜色 |
| heatmap | 对象 | 热力图配色方案 |

**颜色配置说明：**

颜色使用十六进制格式，可自定义严重度显示颜色：

```yaml
severity_colors:
  CRITICAL: "#dc3545"  # 红色
  WARNING: "#ffc107"    # 黄色
  INFO: "#28a745"      # 绿色
```

### output

输出格式相关的配置。

| 配置项 | 类型 | 说明 |
|--------|------|------|
| default_format | 字符串 | 默认输出格式（json/csv/excel） |
| json.indent | 整数 | JSON缩进空格数 |
| json.ensure_ascii | 布尔 | JSON是否转义非ASCII字符 |
| csv.encoding | 字符串 | CSV文件编码 |
| excel.engine | 字符串 | Excel引擎（openpyxl/xlsxwriter） |

## 使用自定义配置

### 通过CLI参数指定

```bash
python -m src.cli analyze -i data/sample_handoffs.csv -c config/my_config.yaml
```

### 在代码中加载

```python
from src.config import Config

# 加载自定义配置
config = Config("config/my_config.yaml")

# 使用配置
extractor = SignalExtractor(config=config)
```

### 部分覆盖配置

可以使用默认配置并覆盖部分选项：

```python
from src.config import Config, DEFAULT_CONFIG_PATH

# 加载默认配置
config = Config(DEFAULT_CONFIG_PATH)

# 修改特定配置项
config.set("loss_detection.time_window_hours", 12)
```

## 配置验证

工具启动时会验证配置文件的格式和内容：

1. **格式验证**：检查YAML语法
2. **类型验证**：检查配置值类型是否正确
3. **完整性检查**：检查必需配置项是否存在

如配置有误，工具会输出警告并使用默认值。

## 配置优先级

命令行参数 > 代码中设置的配置 > 配置文件 > 默认值