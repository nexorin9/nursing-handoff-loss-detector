# 输入文件格式说明

## 支持的格式

本工具支持 **CSV** 和 **JSON** 两种输入文件格式。

## CSV格式

### 必需字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| PatientID | 字符串 | 患者唯一标识符 |
| Datetime | 字符串 | 交班时间，格式：YYYY-MM-DD HH:MM:SS |
| Dept | 字符串 | 科室名称 |
| Nurse | 字符串 | 交班护士姓名 |
| Role | 字符串 | 角色（如：责任护士/接班护士） |
| Situation | 字符串 | SBAR-S：患者情况概述 |
| Background | 字符串 | SBAR-B：背景信息 |
| Assessment | 字符串 | SBAR-A：护理评估 |
| Recommendation | 字符串 | SBAR-R：建议/后续计划 |

### 可选字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| PrecedingSignal | 字符串 | 前序环节提及的关键信息（用于训练数据标注） |

### CSV示例

```csv
PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2024-01-15 08:00:00,心内科,张三,责任护士,患者男性72岁,既往高血压病史10年,今日血压140/90,继续监测血压,血压偏高
P001,2024-01-15 14:00:00,心内科,李四,接班护士,交班患者情况,既往高血压病史,患者主诉头晕,通知医生评估,血压偏高
P001,2024-01-15 20:00:00,心内科,王五,接班护士,交班,-,-,-,
P002,2024-01-15 09:00:00,呼吸科,赵六,责任护士,患者女性65岁,慢阻肺病史5年,血氧95%,持续低流量吸氧,血氧略低
P002,2024-01-15 15:00:00,呼吸科,孙七,接班护士,交班患者情况,慢阻肺病史,血氧97%,停止吸氧,
```

### 注意事项

- 字段名大小写不敏感（会自动转换为小写处理）
- 时间字段支持多种格式：`YYYY-MM-DD HH:MM:SS`、`YYYY/MM/DD HH:MM:SS`、`YYYYMMDDHHMMSS`
- SBAR各字段可为空，但建议至少填写Situation
- CSV文件编码建议使用UTF-8

## JSON格式

### 格式1：数组格式

```json
[
  {
    "PatientID": "P001",
    "Datetime": "2024-01-15 08:00:00",
    "Dept": "心内科",
    "Nurse": "张三",
    "Role": "责任护士",
    "Situation": "患者男性72岁",
    "Background": "既往高血压病史10年",
    "Assessment": "今日血压140/90",
    "Recommendation": "继续监测血压",
    "PrecedingSignal": "血压偏高"
  },
  {
    "PatientID": "P001",
    "Datetime": "2024-01-15 14:00:00",
    "Dept": "心内科",
    "Nurse": "李四",
    "Role": "接班护士",
    "Situation": "交班患者情况",
    "Background": "既往高血压病史",
    "Assessment": "患者主诉头晕",
    "Recommendation": "通知医生评估",
    "PrecedingSignal": "血压偏高"
  }
]
```

### 格式2：对象格式（包含records字段）

```json
{
  "records": [
    {
      "PatientID": "P001",
      "Datetime": "2024-01-15 08:00:00",
      "Dept": "心内科",
      "Nurse": "张三",
      "Role": "责任护士",
      "Situation": "患者男性72岁",
      "Background": "既往高血压病史10年",
      "Assessment": "今日血压140/90",
      "Recommendation": "继续监测血压"
    }
  ],
  "metadata": {
    "version": "1.0",
    "hospital": "示例医院",
    "department": "护理部"
  }
}
```

### 格式3：单条记录

```json
{
  "PatientID": "P001",
  "Datetime": "2024-01-15 08:00:00",
  "Dept": "心内科",
  "Nurse": "张三",
  "Role": "责任护士",
  "Situation": "患者男性72岁",
  "Background": "既往高血压病史10年",
  "Assessment": "今日血压140/90",
  "Recommendation": "继续监测血压"
}
```

### JSON字段说明

所有字段名大小写敏感，建议使用驼峰式或下划线式命名。

支持的字段名变体：
- `PatientID` / `patientid` / `patient_id`
- `Datetime` / `datetime` / `date_time` / `time`
- `Dept` / `dept` / `department`

## SBAR字段说明

SBAR是一种标准化的沟通模式，适用于护理交班：

### Situation（情况）

**必填**

当前患者的状态概述，应包含：
- 患者身份（姓名/ID、年龄、性别）
- 当前主要问题或情况

**示例：**
- "患者男性72岁，主诉胸闷"
- "P001，女性，65岁，今日行腹腔镜胆囊切除术"

### Background（背景）

**建议填写**

与当前情况相关的病史或背景信息：
- 主要诊断
- 既往病史
- 过敏史
- 特殊社会因素

**示例：**
- "既往高血压病史10年，糖尿病史5年"
- "有青霉素过敏史"

### Assessment（评估）

**建议填写**

护士对患者当前状态的评估：
- 生命体征
- 症状变化
- 护理查体结果
- 实验室/影像学发现

**示例：**
- "血压150/95，心率88，体温36.8"
- "腹部切口敷料干燥，无渗血渗液"

### Recommendation（建议）

**建议填写**

后续护理计划或建议：
- 观察要点
- 护理措施
- 需关注的问题
- 需完成的操作

**示例：**
- "继续监测血压，异常及时通知医生"
- "术后6小时后可下床活动"

## 数据验证

工具会自动验证输入数据：

1. **文件存在性检查**：文件路径必须存在
2. **格式识别**：自动识别CSV或JSON格式
3. **字段完整性**：检查必需字段是否存在
4. **时间顺序**：同一患者的多条记录按时间排序

## 示例数据

项目自带示例数据，位于 `data/` 目录：

- `sample_handoffs.csv` - CSV格式示例
- `sample_handoffs.json` - JSON格式示例

示例数据包含5个患者的完整交班链，每条包含2-3个交接环节，覆盖正常和信息丢失样本。