"""
pytest配置和测试fixture
"""

import pytest
import pandas as pd
import json
from pathlib import Path
from typing import Dict, Any


# 标准测试数据 - 两个患者的交班链
STANDARD_SAMPLE_CSV = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察，准备硝酸甘油,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
P001,2026-03-15 09:00,心内科,王五,接班护士,患者胸闷缓解,冠心病史3年,心电图恢复正常,常规护理,无
P002,2026-03-15 10:00,呼吸科,赵六,护士长,患者发热3天,慢阻肺史,双肺呼吸音粗,退热处理,体温38.5℃
P002,2026-03-15 11:00,呼吸科,孙七,责任护士,患者体温下降,慢阻肺史,肺部感染,继续抗感染,无
"""

STANDARD_SAMPLE_JSON = [
    {
        "PatientID": "P003",
        "Datetime": "2026-03-15 14:00",
        "Dept": "消化科",
        "Nurse": "周八",
        "Role": "护士长",
        "Situation": "患者腹痛6小时",
        "Background": "胃溃疡史",
        "Assessment": "腹部压痛",
        "Recommendation": "解痉止痛",
        "PrecedingSignal": "血压120/80mmHg"
    },
    {
        "PatientID": "P003",
        "Datetime": "2026-03-15 15:00",
        "Dept": "消化科",
        "Nurse": "吴九",
        "Role": "责任护士",
        "Situation": "患者腹痛缓解",
        "Background": "胃溃疡史",
        "Assessment": "腹部平软",
        "Recommendation": "继续观察",
        "PrecedingSignal": "无"
    },
    {
        "PatientID": "P003",
        "Datetime": "2026-03-15 16:00",
        "Dept": "消化科",
        "Nurse": "郑十",
        "Role": "接班护士",
        "Situation": "患者无不适",
        "Background": "胃溃疡史",
        "Assessment": "一般情况好",
        "Recommendation": "常规护理",
        "PrecedingSignal": "无"
    }
]


@pytest.fixture
def standard_csv_content() -> str:
    """标准CSV测试数据内容"""
    return STANDARD_SAMPLE_CSV


@pytest.fixture
def standard_json_content() -> list:
    """标准JSON测试数据内容"""
    return STANDARD_SAMPLE_JSON


@pytest.fixture
def sample_handoffs_df(standard_csv_content: str) -> pd.DataFrame:
    """标准测试DataFrame"""
    from io import StringIO
    df = pd.read_csv(StringIO(standard_csv_content))
    return df


@pytest.fixture
def sample_handoffs_json(standard_json_content: list) -> list:
    """标准JSON测试数据"""
    return standard_json_content


@pytest.fixture
def sample_csv_file(tmp_path: Path, standard_csv_content: str) -> Path:
    """创建临时CSV测试文件"""
    csv_file = tmp_path / "test_handoffs.csv"
    csv_file.write_text(standard_csv_content, encoding="utf-8")
    return csv_file


@pytest.fixture
def sample_json_file(tmp_path: Path, standard_json_content: list) -> Path:
    """创建临时JSON测试文件"""
    json_file = tmp_path / "test_handoffs.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(standard_json_content, f, ensure_ascii=False, indent=2)
    return json_file


@pytest.fixture
def sample_xlsx_file(tmp_path: Path, standard_csv_content: str) -> Path:
    """创建临时Excel测试文件"""
    xlsx_file = tmp_path / "test_handoffs.xlsx"
    from io import StringIO
    df = pd.read_csv(StringIO(standard_csv_content))
    df.to_excel(xlsx_file, index=False, engine="openpyxl")
    return xlsx_file


@pytest.fixture
def analyzer():
    """创建分析器实例"""
    from src.analyzer import HandoffAnalyzer
    return HandoffAnalyzer()


@pytest.fixture
def data_loader():
    """创建数据加载器实例"""
    from src.data_loader import DataLoader
    return DataLoader()


# 边界情况测试数据

EMPTY_SBAR_CSV = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,,,,,
"""


@pytest.fixture
def empty_sbar_csv() -> str:
    """空SBAR字段的CSV内容"""
    return EMPTY_SBAR_CSV


SINGLE_STEP_CSV = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,患者胸闷,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
"""


@pytest.fixture
def single_step_csv() -> str:
    """单步交班（无丢失可能）"""
    return SINGLE_STEP_CSV


SPECIAL_CHARS_CSV = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P100,2026-03-15 07:30,心内科,张三,护士长,"患者胸闷，含'特殊'字符","冠心病史，「注释」","心电图ST段,改变+测试",密切观察,"血压140/90mmHg,心率80"
"""


@pytest.fixture
def special_chars_csv() -> str:
    """含特殊字符的CSV"""
    return SPECIAL_CHARS_CSV


MULTI_PATIENT_CSV = """PatientID,Datetime,Dept,Nurse,Role,Situation,Background,Assessment,Recommendation,PrecedingSignal
P001,2026-03-15 07:30,心内科,张三,护士长,患者胸闷2小时,冠心病史3年,心电图ST段改变,密切观察,血压140/90mmHg
P001,2026-03-15 08:00,心内科,李四,责任护士,患者胸闷持续,冠心病史,ST段改变明显,继续监护,无
P002,2026-03-15 09:00,呼吸科,王五,护士长,患者发热,肺炎史,肺部浸润,抗感染治疗,体温38.5℃
P002,2026-03-15 10:00,呼吸科,赵六,责任护士,患者仍发热,肺炎史,感染未控制,加强抗感染,无
P003,2026-03-15 11:00,消化科,孙七,护士长,患者腹痛,胃炎史,腹部压痛,解痉止痛,血压正常
"""


@pytest.fixture
def multi_patient_csv() -> str:
    """多患者（3个）批量测试数据"""
    return MULTI_PATIENT_CSV


NESTED_JSON = {
    "data": [
        {
            "PatientID": "P100",
            "Datetime": "2026-03-15 14:00",
            "Dept": "神经科",
            "Nurse": "钱一",
            "Role": "护士长",
            "Situation": "患者头痛",
            "Background": "偏头痛史",
            "Assessment": "头痛剧烈",
            "Recommendation": "止痛处理",
            "PrecedingSignal": "血压130/85mmHg"
        }
    ]
}


@pytest.fixture
def nested_json() -> Dict[str, Any]:
    """嵌套JSON格式（带data字段）"""
    return NESTED_JSON


@pytest.fixture
def nested_json_file(tmp_path: Path, nested_json: Dict[str, Any]) -> Path:
    """创建嵌套JSON测试文件"""
    json_file = tmp_path / "nested_handoffs.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(nested_json, f, ensure_ascii=False, indent=2)
    return json_file
