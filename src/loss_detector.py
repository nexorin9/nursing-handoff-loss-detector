"""
信息丢失判定引擎
判定信息是否「丢失」（在后续环节消失且无合理解释）
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum

from src.signal_tracker import SignalTimeline


class LossType(Enum):
    """丢失类型枚举"""
    COMPLETE_LOSS = "CompleteLoss"       # 完全消失：信号在后续所有环节都未出现
    PARTIAL_LOSS = "PartialLoss"         # 部分消失：信号在部分后续环节消失
    NORMAL_RESOLUTION = "NormalResolution"  # 正常消失：有合理解释（已处理、医嘱已开等）
    NO_LOSS = "NoLoss"                   # 未丢失：信号持续存在


class Severity(Enum):
    """严重度枚举"""
    CRITICAL = "CRITICAL"   # 严重：可能影响患者安全
    WARNING = "WARNING"      # 警告：需要关注
    INFO = "INFO"            # 提示：轻微或正常


@dataclass
class LossDetectionResult:
    """丢失检测结果数据类"""
    signal_id: str
    signal_type: str
    signal_value: str
    loss_type: str
    severity: str
    explanation_needed: bool
    possible_reason: str
    first_seen: str
    last_seen: str
    disappeared_after_record: Optional[int]
    appeared_in_records: List[int]
    original_signals: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ClinicalContext:
    """临床上下文信息（用于丢失原因推断）"""
    patient_id: str
    diagnosis: List[str]          # 诊断列表
    current_medications: List[str]  # 当前用药
    pending_orders: List[str]     # 待执行医嘱
    recent_interventions: List[str]  # 最近处置


# 症状消失的可能原因（按类型分类）
SYMPTOM_RESOLUTION_PATTERNS = {
    # 疼痛类
    "疼痛": ["缓解", "消失", "好转", "减轻", "改善", "消退", "已止痛", "镇痛"],
    "胸痛": ["缓解", "消失", "好转", "心绞痛已控制", "已止痛"],
    "腹痛": ["缓解", "消失", "好转", "腹部平软", "已对症处理"],
    "头痛": ["缓解", "消失", "好转", "已止痛"],
    # 呼吸类
    "呼吸困难": ["缓解", "好转", "呼吸平稳", "已吸氧", "SpO2回升"],
    "气促": ["缓解", "好转", "呼吸平稳", "已处理"],
    "胸闷": ["缓解", "好转", "心电图正常", "已处理"],
    # 消化类
    "恶心": ["缓解", "消失", "好转", "已止吐", "进食可"],
    "呕吐": ["缓解", "消失", "好转", "已止吐", "未再呕吐"],
    "腹泻": ["缓解", "好转", "大便正常", "已止泻"],
    "腹胀": ["缓解", "好转", "肛门排气", "已处理"],
    # 意识类
    "意识障碍": ["清醒", "好转", "GCS评分提高", "已处理"],
    "嗜睡": ["清醒", "好转", "精神可"],
    # 发热类
    "发热": ["体温正常", "退热", "体温下降", "已抗感染"],
    "发烧": ["体温正常", "退热", "体温下降", "已抗感染"],
    # 水肿类
    "水肿": ["消退", "好转", "利尿", "消肿"],
    "浮肿": ["消退", "好转", "利尿", "消肿"],
    # 皮疹类
    "皮疹": ["消退", "消失", "好转", "已抗过敏"],
}

# 体征正常的可能原因
VITAL_SIGN_RESOLUTION_PATTERNS = {
    "BP": ["血压正常", "血压稳定", "已降压", "已处理"],
    "T": ["体温正常", "退热", "已降温"],
    "HR": ["心率正常", "心率稳定", "心律整齐", "已处理"],
    "RR": ["呼吸平稳", "呼吸正常", "已处理"],
    "SpO2": ["血氧正常", "SpO2回升", "已吸氧"],
    "BG": ["血糖正常", "血糖稳定", "已降糖", "已处理"],
}

# 处置/医嘱类信号消失的可能原因
ACTION_RESOLUTION_PATTERNS = {
    "CT": ["已完成CT", "CT已做", "CT结果回报"],
    "MRI": ["已完成MRI", "MRI已做"],
    "心电图": ["已完成心电图", "心电图已做", "心电图结果正常"],
    "血常规": ["结果回报", "血常规已出", "已抽血"],
    "尿常规": ["结果回报", "尿常规已出", "已留尿"],
    "静脉滴注": ["已完成", "静滴结束", "已输注"],
    "雾化吸入": ["已完成", "雾化结束", "已做"],
    "换药": ["换药完成", "伤口愈合好", "已换药"],
    "导尿": ["导尿成功", "已留置导尿"],
    "吸痰": ["痰液减少", "已吸痰"],
}

# 注意事项消失的可能原因
CAUTION_RESOLUTION_PATTERNS = {
    "过敏": ["已脱敏", "无过敏反应", "过敏已控制"],
    "坠床": ["已采取防护", "床栏已拉", "防坠床措施已落实"],
    "跌倒": ["已采取防护", "防跌倒措施已落实", "患者已清醒"],
    "压疮": ["皮肤完整", "无压疮", "已翻身", "压疮已愈合"],
    "管道": ["管道固定好", "管道通畅", "管道已拔除"],
    "禁食": ["已进食", "肠内营养", "解除禁食"],
    "隔离": ["解除隔离", "隔离已取消", "感染已控制"],
}


def _match_resolution(signal_value: str, patterns: Dict[str, List[str]]) -> Tuple[bool, str]:
    """
    检查信号消失是否有合理解释。

    Returns:
        (is_resolved, reason)
    """
    for base_keyword, resolution_words in patterns.items():
        if base_keyword in signal_value:
            return True, f"关键词「{base_keyword}」相关"
    return False, ""


def _infer_possible_reason(signal_id: str, signal_value: str) -> str:
    """
    推断信号消失的可能原因。
    """
    reasons = []

    # 症状类
    for symptom, resolutions in SYMPTOM_RESOLUTION_PATTERNS.items():
        if symptom in signal_value:
            reasons.append(f"症状「{symptom}」可能已缓解或消退")
            break

    # 体征类
    for vital, resolutions in VITAL_SIGN_RESOLUTION_PATTERNS.items():
        if f"{vital}:" in signal_id or vital in signal_value:
            reasons.append(f"体征「{vital}」可能已恢复正常或已处理")
            break

    # 处置类
    for action, resolutions in ACTION_RESOLUTION_PATTERNS.items():
        if action in signal_value:
            reasons.append(f"处置「{action}」可能已完成或医嘱已执行")
            break

    # 注意事项类
    for caution, resolutions in CAUTION_RESOLUTION_PATTERNS.items():
        if caution in signal_value:
            reasons.append(f"注意事项「{caution}」风险可能已解除")
            break

    # 未知
    if not reasons:
        reasons.append("原因不明，需人工核查")

    return "；".join(reasons)


def _determine_severity(signal_type: str, signal_value: str, loss_type: str) -> str:
    """
    根据信号类型、值和丢失类型确定严重度。
    """
    if loss_type == LossType.NORMAL_RESOLUTION.value:
        return Severity.INFO.value

    if loss_type == LossType.NO_LOSS.value:
        return Severity.INFO.value

    # 高危信号类型
    high_risk_signals = {
        "意识障碍", "昏迷", "呼吸困难", "气促", "胸痛",
        "心绞痛", "心肌梗死", "脑梗死", "脑出血", "肺栓塞",
        "过敏性休克", "过敏", "休克", "败血症", "脓毒症",
        "大出血", "咯血", "呕血", "便血",
    }

    # 高危关键词
    high_risk_keywords = [
        "意识障碍", "昏迷", "呼吸困难", "气促", "胸痛",
        "心绞痛", "脑梗", "脑出血", "肺栓", "过敏",
        "休克", "败血症", "出血", "咯血", "呕血", "便血",
        "SpO2", "血压", "心率",
    ]

    # 检查是否是高危信号
    is_high_risk = any(kw in signal_value for kw in high_risk_keywords)

    if is_high_risk and loss_type == LossType.COMPLETE_LOSS.value:
        return Severity.CRITICAL.value

    if is_high_risk and loss_type == LossType.PARTIAL_LOSS.value:
        return Severity.WARNING.value

    # 中等症状
    medium_risk_signals = {
        "发热", "发烧", "水肿", "腹胀", "恶心", "呕吐",
        "腹泻", "腹痛", "胸闷", "头晕", "皮疹",
    }

    if any(sig in signal_value for sig in medium_risk_signals):
        return Severity.WARNING.value

    return Severity.WARNING.value


def _check_clinical_resolution(
    timeline: SignalTimeline,
    subsequent_records: List[Dict[str, Any]]
) -> Tuple[bool, str]:
    """
    检查信号消失是否有合理解释（基于临床上下文）。

    检查后续记录中是否出现：
    1. 症状缓解的关键词
    2. 体征恢复正常的描述
    3. 医嘱已执行的证据
    4. 相关处置完成的记录

    Returns:
        (is_resolved, reason)
    """
    if not subsequent_records:
        return False, ""

    signal_type = timeline.signal_id.split(":")[0]
    signal_value = timeline.signal_value if hasattr(timeline, 'signal_value') else ""

    # 收集后续记录的所有文本
    all_texts = []
    for record in subsequent_records:
        texts = [
            str(record.get("situation", "")),
            str(record.get("background", "")),
            str(record.get("assessment", "")),
            str(record.get("recommendation", "")),
        ]
        all_texts.extend(texts)

    combined_text = " ".join(all_texts)

    # 症状类：检查是否有缓解关键词
    if signal_type == "Symptom":
        for symptom, resolutions in SYMPTOM_RESOLUTION_PATTERNS.items():
            if symptom in signal_value:
                for resolution in resolutions:
                    if resolution in combined_text:
                        return True, f"症状「{symptom}」已在后续记录中出现「{resolution}」"

    # 体征类：检查是否恢复正常
    if signal_type == "VitalSign":
        for vital, resolutions in VITAL_SIGN_RESOLUTION_PATTERNS.items():
            if f"{vital}:" in timeline.signal_id or vital in signal_value:
                for resolution in resolutions:
                    if resolution in combined_text:
                        return True, f"体征「{vital}」已在后续记录中出现「{resolution}」"

    # 处置类：检查是否已完成
    if signal_type == "Action":
        for action, resolutions in ACTION_RESOLUTION_PATTERNS.items():
            if action in signal_value:
                for resolution in resolutions:
                    if resolution in combined_text:
                        return True, f"处置「{action}」已在后续记录中出现「{resolution}」"

    # 注意事项类：检查风险是否已解除
    if signal_type == "Caution":
        for caution, resolutions in CAUTION_RESOLUTION_PATTERNS.items():
            if caution in signal_value:
                for resolution in resolutions:
                    if resolution in combined_text:
                        return True, f"注意事项「{caution}」已在后续记录中出现「{resolution}」"

    return False, ""


def detect_loss(
    signal_timeline: SignalTimeline,
    clinical_context: Optional[ClinicalContext] = None
) -> LossDetectionResult:
    """
    判定单个信息点是否「丢失」。

    Args:
        signal_timeline: 信息点时间线（来自SignalTracker）
        clinical_context: 临床上下文（可选，用于更精确的丢失判定）

    Returns:
        LossDetectionResult：丢失检测结果
    """
    # 获取信号类型和值
    parts = signal_timeline.signal_id.split(":", 1)
    signal_type = parts[0] if len(parts) > 0 else "Unknown"
    signal_value = parts[1] if len(parts) > 1 else ""

    # 获取原始信号值
    original_values = [sig.get("value", "") for sig in signal_timeline.original_signals]
    original_value = original_values[0] if original_values else signal_value

    # 判断丢失类型
    if signal_timeline.resolution_status == "active":
        loss_type = LossType.NO_LOSS.value
        explanation_needed = False
        possible_reason = "信号持续活跃，未消失"
        disappeared_after = None
    elif signal_timeline.resolution_status == "resolved":
        loss_type = LossType.NORMAL_RESOLUTION.value
        explanation_needed = False
        possible_reason = "信号已正常解决（如症状缓解、体征恢复正常等）"
        disappeared_after = signal_timeline.disappeared_after
    elif signal_timeline.resolution_status == "lost":
        # 需要判断是部分消失还是完全消失
        if signal_timeline.disappeared_after is not None:
            # 检查消失后是否还有后续记录
            # 如果 disappeared_after < len(appeared_in) - 1 说明是部分消失
            appeared_count = len(signal_timeline.appeared_in)
            total_records_hint = signal_timeline.last_seen_record + 1
            if signal_timeline.disappeared_after < signal_timeline.last_seen_record:
                loss_type = LossType.PARTIAL_LOSS.value
            else:
                loss_type = LossType.COMPLETE_LOSS.value
        else:
            loss_type = LossType.COMPLETE_LOSS.value
        explanation_needed = True
        possible_reason = _infer_possible_reason(signal_timeline.signal_id, original_value)
        disappeared_after = signal_timeline.disappeared_after
    else:
        loss_type = LossType.NO_LOSS.value
        explanation_needed = False
        possible_reason = "状态未知"
        disappeared_after = None

    # 确定严重度
    severity = _determine_severity(signal_type, original_value, loss_type)

    return LossDetectionResult(
        signal_id=signal_timeline.signal_id,
        signal_type=signal_type,
        signal_value=original_value,
        loss_type=loss_type,
        severity=severity,
        explanation_needed=explanation_needed,
        possible_reason=possible_reason,
        first_seen=signal_timeline.first_seen,
        last_seen=signal_timeline.last_seen,
        disappeared_after_record=disappeared_after,
        appeared_in_records=signal_timeline.appeared_in,
        original_signals=signal_timeline.original_signals
    )


def detect_batch_losses(
    timelines: List[SignalTimeline],
    clinical_context: Optional[ClinicalContext] = None
) -> List[LossDetectionResult]:
    """
    批量检测信息丢失。

    Args:
        timelines: 时间线列表（来自SignalTracker.build_timeline）
        clinical_context: 临床上下文

    Returns:
        丢失检测结果列表
    """
    results = []
    for timeline in timelines:
        result = detect_loss(timeline, clinical_context)
        results.append(result)
    return results


def filter_loss_only(results: List[LossDetectionResult]) -> List[LossDetectionResult]:
    """过滤出只包含真正需要关注的信息（排除正常解决和未丢失）"""
    return [
        r for r in results
        if r.loss_type in [LossType.COMPLETE_LOSS.value, LossType.PARTIAL_LOSS.value]
    ]


def filter_critical(results: List[LossDetectionResult]) -> List[LossDetectionResult]:
    """过滤出严重级别为CRITICAL的结果"""
    return [r for r in results if r.severity == Severity.CRITICAL.value]


def filter_warning(results: List[LossDetectionResult]) -> List[LossDetectionResult]:
    """过滤出严重级别为WARNING的结果"""
    return [r for r in results if r.severity == Severity.WARNING.value]


class LossDetector:
    """信息丢失检测器类，封装检测逻辑"""

    def __init__(self, clinical_context: Optional[ClinicalContext] = None):
        self.clinical_context = clinical_context
        self.results: List[LossDetectionResult] = []

    def detect(self, timeline: SignalTimeline) -> LossDetectionResult:
        """检测单个时间线"""
        result = detect_loss(timeline, self.clinical_context)
        self.results.append(result)
        return result

    def detect_batch(self, timelines: List[SignalTimeline]) -> List[LossDetectionResult]:
        """批量检测"""
        self.results = detect_batch_losses(timelines, self.clinical_context)
        return self.results

    def get_loss_summary(self) -> Dict[str, Any]:
        """获取丢失汇总统计"""
        if not self.results:
            return {
                "total": 0,
                "by_loss_type": {},
                "by_severity": {},
                "by_signal_type": {},
            }

        by_loss_type: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}
        by_signal_type: Dict[str, int] = {}

        for r in self.results:
            by_loss_type[r.loss_type] = by_loss_type.get(r.loss_type, 0) + 1
            by_severity[r.severity] = by_severity.get(r.severity, 0) + 1
            by_signal_type[r.signal_type] = by_signal_type.get(r.signal_type, 0) + 1

        return {
            "total": len(self.results),
            "by_loss_type": by_loss_type,
            "by_severity": by_severity,
            "by_signal_type": by_signal_type,
            "critical_count": by_severity.get(Severity.CRITICAL.value, 0),
            "warning_count": by_severity.get(Severity.WARNING.value, 0),
            "info_count": by_severity.get(Severity.INFO.value, 0),
            "loss_count": sum(1 for r in self.results if r.loss_type in [
                LossType.COMPLETE_LOSS.value, LossType.PARTIAL_LOSS.value
            ]),
        }
