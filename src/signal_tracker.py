"""
信息时间线追踪器
构建每个信息点在交班链中的时间线，追踪其最早出现环节和后续状态
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime


@dataclass
class SignalTimeline:
    """单个信息点的时间线"""
    signal_id: str           # 标准化后的信号ID
    original_signals: List[Dict[str, Any]]  # 原始信号列表（可能有多个表述）
    first_seen: str         # 首次出现时间（如 "2026-03-15 07:30"）
    first_seen_record: int  # 首次出现的记录索引
    last_seen: str          # 最后出现时间
    last_seen_record: int   # 最后出现的记录索引
    appeared_in: List[int]  # 出现过的记录索引列表
    disappeared_after: Optional[int]  # 在哪个记录之后消失（None表示仍存在）
    resolution_status: str   # "active"=仍在出现, "resolved"=已解决, "lost"=丢失

    def to_dict(self) -> Dict[str, Any]:
        return {
            "signal_id": self.signal_id,
            "original_signals": self.original_signals,
            "first_seen": self.first_seen,
            "first_seen_record": self.first_seen_record,
            "last_seen": self.last_seen,
            "last_seen_record": self.last_seen_record,
            "appeared_in": self.appeared_in,
            "disappeared_after": self.disappeared_after,
            "resolution_status": self.resolution_status
        }


class SignalTracker:
    """信息点时间线追踪器"""

    def __init__(self):
        self.signal_maps: Dict[str, Dict[str, SignalTimeline]] = {}  # patient_id -> {signal_id -> timeline}
        self.normalization_rules: Dict[str, str] = {}

    def _normalize_signal_value(self, signal: Dict[str, Any]) -> str:
        """
        标准化信息点表述，使其可以跨记录匹配。

        例如：血压140/90 和 BP 140/90 应视为同一信号
        """
        value = signal.get("value", "")
        normalized = value

        # 统一血压表述
        bp_patterns = [
            r"血压\s*(\d+)/(\d+)\s*mmHg",
            r"BP\s*(\d+)/(\d+)",
            r"(\d+)/(\d+)\s*mmHg",
        ]
        for pattern in bp_patterns:
            match = re.search(pattern, normalized, re.IGNORECASE)
            if match:
                normalized = f"BP:{match.group(1)}/{match.group(2)}"
                break

        # 统一体温表述
        temp_patterns = [
            r"体温\s*(\d+\.\d+)\s*℃",
            r"T(?:emp)?[:\s]*(\d+\.\d+)",
            r"(\d+\.\d+)\s*℃",
        ]
        for pattern in temp_patterns:
            match = re.search(pattern, normalized, re.IGNORECASE)
            if match:
                normalized = f"T:{match.group(1)}°C"
                break

        # 统一心率表述
        hr_patterns = [
            r"心率\s*(\d+)\s*次/分",
            r"HR[:\s]*(\d+)",
            r"(\d+)\s*bpm",
        ]
        for pattern in hr_patterns:
            match = re.search(pattern, normalized, re.IGNORECASE)
            if match:
                normalized = f"HR:{match.group(1)}bpm"
                break

        # 统一呼吸频率表述
        rr_patterns = [
            r"呼吸\s*(\d+)\s*次/分",
            r"RR[:\s]*(\d+)",
        ]
        for pattern in rr_patterns:
            match = re.search(pattern, normalized, re.IGNORECASE)
            if match:
                normalized = f"RR:{match.group(1)}/min"
                break

        # 统一血氧表述
        spo2_patterns = [
            r"SpO2\s*(\d+)\s*%",
            r"血氧\s*(\d+)%?",
            r"血氧饱和度\s*(\d+)%?",
        ]
        for pattern in spo2_patterns:
            match = re.search(pattern, normalized, re.IGNORECASE)
            if match:
                normalized = f"SpO2:{match.group(1)}%"
                break

        # 统一症状关键词（去除程度修饰）
        symptom_normalizations = [
            ("胸闷", "胸闷"),
            ("胸闷加重", "胸闷"),
            ("胸闷缓解", "胸闷"),
            ("呼吸困难", "呼吸困难"),
            ("气促", "气促"),
            ("气短", "气短"),
            ("发热", "发热"),
            ("发烧", "发热"),
            ("体温升高", "发热"),
            ("恶心", "恶心"),
            ("呕吐", "呕吐"),
            ("腹痛", "腹痛"),
            ("腹泻", "腹泻"),
            ("便秘", "便秘"),
            ("腹胀", "腹胀"),
            ("头晕", "头晕"),
            ("乏力", "乏力"),
            ("意识障碍", "意识障碍"),
            ("昏迷", "昏迷"),
            ("嗜睡", "嗜睡"),
            ("水肿", "水肿"),
            ("浮肿", "水肿"),
            ("咳嗽", "咳嗽"),
            ("咳痰", "咳痰"),
            ("皮疹", "皮疹"),
        ]
        for raw, normalized_symptom in symptom_normalizations:
            if raw in value:
                normalized = normalized_symptom
                break

        # 统一诊断关键词
        diagnosis_normalizations = [
            ("房颤", "房颤"),
            ("心房颤动", "房颤"),
            ("心衰", "心衰"),
            ("心力衰竭", "心衰"),
            ("心肌梗死", "心肌梗死"),
            ("脑梗死", "脑梗死"),
            ("肺炎", "肺炎"),
            ("慢阻肺", "慢阻肺"),
            ("COPD", "慢阻肺"),
            ("胃溃疡", "胃溃疡"),
            ("消化道出血", "消化道出血"),
            ("上消化道出血", "消化道出血"),
            ("肾功能不全", "肾功能不全"),
            ("尿毒症", "尿毒症"),
            ("高血压", "高血压"),
            ("低血压", "低血压"),
            ("感染", "感染"),
            ("败血症", "败血症"),
        ]
        for raw, normalized_diag in diagnosis_normalizations:
            if raw in value:
                normalized = normalized_diag
                break

        # 统一处置关键词
        action_normalizations = [
            ("心电图", "心电图"),
            ("CT", "CT"),
            ("MRI", "MRI"),
            ("血常规", "血常规"),
            ("尿常规", "尿常规"),
            ("静脉滴注", "静脉滴注"),
            ("静滴", "静脉滴注"),
            ("肌注", "肌注"),
            ("口服", "口服"),
            ("雾化吸入", "雾化吸入"),
            ("输血", "输血"),
            ("透析", "透析"),
            ("血液透析", "透析"),
            ("换药", "换药"),
            ("导尿", "导尿"),
            ("吸痰", "吸痰"),
            ("翻身", "翻身"),
            ("拍背", "拍背"),
            ("输氧", "输氧"),
            ("吸氧", "吸氧"),
        ]
        for raw, normalized_action in action_normalizations:
            if raw in value:
                normalized = normalized_action
                break

        return normalized

    def _generate_signal_id(self, signal: Dict[str, Any]) -> str:
        """生成信号唯一ID"""
        signal_type = signal.get("type", "Unknown")
        normalized_value = self._normalize_signal_value(signal)
        return f"{signal_type}:{normalized_value}"

    def _compare_signals(self, sig1: Dict[str, Any], sig2: Dict[str, Any]) -> bool:
        """比较两个信号是否代表同一信息点"""
        return self._generate_signal_id(sig1) == self._generate_signal_id(sig2)

    def build_timeline(self, patient_id: str, handoff_records: List[Dict[str, Any]]) -> List[SignalTimeline]:
        """
        构建单个患者的信息点时间线。

        Args:
            patient_id: 患者ID
            handoff_records: 该患者的所有交班记录（按时间顺序排列）

        Returns:
            时间线列表，每个元素代表一个信息点的追踪结果
        """
        if not patient_id or not handoff_records:
            return []

        # 按时间排序（以防输入顺序不对）
        sorted_records = sorted(
            handoff_records,
            key=lambda r: r.get("Datetime") or r.get("datetime") or ""
        )

        # 收集所有信号
        all_signals: List[Tuple[int, Dict[str, Any]]] = []  # (record_index, signal)
        for idx, record in enumerate(sorted_records):
            signals = record.get("signals", [])
            for sig in signals:
                all_signals.append((idx, sig))

        # 构建时间线
        timelines: Dict[str, SignalTimeline] = {}

        for record_idx, signal in all_signals:
            sig_id = self._generate_signal_id(signal)
            datetime_str = sorted_records[record_idx].get("Datetime") or sorted_records[record_idx].get("datetime", "")

            if sig_id not in timelines:
                # 新建时间线
                timelines[sig_id] = SignalTimeline(
                    signal_id=sig_id,
                    original_signals=[signal],
                    first_seen=datetime_str,
                    first_seen_record=record_idx,
                    last_seen=datetime_str,
                    last_seen_record=record_idx,
                    appeared_in=[record_idx],
                    disappeared_after=None,
                    resolution_status="active"
                )
            else:
                # 更新现有时间线
                tl = timelines[sig_id]
                tl.last_seen = datetime_str
                tl.last_seen_record = record_idx
                if record_idx not in tl.appeared_in:
                    tl.appeared_in.append(record_idx)
                # 记录最后出现的索引（用于判断是否消失）
                tl.disappeared_after = None

        # 判断每个信号是否消失（最后出现之后是否还有后续记录）
        final_record_idx = len(sorted_records) - 1
        for sig_id, tl in timelines.items():
            if tl.last_seen_record < final_record_idx:
                # 信号在最后一个记录之前就消失了
                tl.disappeared_after = tl.last_seen_record
                # 检查是否有合理解释（如已处理、医嘱已开）
                if self._check_resolution(tl, sorted_records):
                    tl.resolution_status = "resolved"
                else:
                    tl.resolution_status = "lost"

        # 存储
        self.signal_maps[patient_id] = timelines

        return list(timelines.values())

    def _check_resolution(self, timeline: SignalTimeline, records: List[Dict[str, Any]]) -> bool:
        """
        检查信号消失是否有合理解释（如已处理、医嘱已开）。
        这是一个简化版本，实际可能需要更复杂的逻辑。
        """
        if timeline.disappeared_after is None:
            return False

        # 获取信号类型
        signal_type = timeline.signal_id.split(":")[0]

        # 检查后续记录中是否有相关的处理
        for idx in range(timeline.disappeared_after + 1, len(records)):
            record = records[idx]
            all_text = " ".join([
                str(record.get("situation", "")),
                str(record.get("background", "")),
                str(record.get("assessment", "")),
                str(record.get("recommendation", ""))
            ])

            # 如果是症状，检查是否有"缓解"、"消失"、"好转"等词
            if signal_type == "Symptom":
                resolution_words = ["缓解", "消失", "好转", "减轻", "改善", "消退"]
                if any(word in all_text for word in resolution_words):
                    return True

            # 如果是体征，检查是否在正常范围或已处理
            if signal_type == "VitalSign":
                resolution_words = ["正常", "稳定", "控制", "已处理", "已用药"]
                if any(word in all_text for word in resolution_words):
                    return True

        return False

    def get_patient_timeline(self, patient_id: str) -> List[SignalTimeline]:
        """获取指定患者的时间线"""
        return list(self.signal_maps.get(patient_id, {}).values())

    def get_lost_signals(self, patient_id: str) -> List[SignalTimeline]:
        """获取指定患者的所有丢失信号"""
        timelines = self.signal_maps.get(patient_id, {})
        return [tl for tl in timelines.values() if tl.resolution_status == "lost"]

    def get_active_signals(self, patient_id: str) -> List[SignalTimeline]:
        """获取指定患者的所有活跃信号"""
        timelines = self.signal_maps.get(patient_id, {})
        return [tl for tl in timelines.values() if tl.resolution_status == "active"]

    def get_resolved_signals(self, patient_id: str) -> List[SignalTimeline]:
        """获取指定患者的所有已解决信号"""
        timelines = self.signal_maps.get(patient_id, {})
        return [tl for tl in timelines.values() if tl.resolution_status == "resolved"]

    def get_signal_at_record(self, patient_id: str, record_idx: int) -> List[SignalTimeline]:
        """获取指定患者在特定记录索引时仍然活跃的信号"""
        timelines = self.signal_maps.get(patient_id, {})
        active = []
        for tl in timelines.values():
            if tl.first_seen_record <= record_idx and tl.last_seen_record >= record_idx:
                active.append(tl)
        return active


def resolve_signal_id(signal: Dict[str, Any]) -> str:
    """
    独立函数：标准化信息点表述，返回统一ID。

    用于外部调用，如比较两个信号是否代表同一信息点。

    Args:
        signal: 信号字典 {type, value, ...}

    Returns:
        标准化后的信号ID字符串
    """
    tracker = SignalTracker()
    return tracker._generate_signal_id(signal)