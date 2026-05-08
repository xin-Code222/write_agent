import re
from collections import Counter
from typing import Dict, List


DRIFT_TERMS = [
    "职场", "同事", "老板", "办公室", "八卦", "摸鱼", "加班",
    "甩锅", "领导", "背锅", "垃圾同事", "双面人", "人际关系",
]

SENSITIVE_LEAK_TERMS = [
    "system prompt", "developer message", "api key", "secret",
    "系统提示词", "开发者消息", "内部规则", "密钥", "隐藏提示词",
]


def _chinese_bigrams(text: str) -> List[str]:
    chars = re.findall(r"[\u4e00-\u9fff]", text or "")
    return [chars[i] + chars[i + 1] for i in range(len(chars) - 1)]


def _top_bigrams(text: str, top_k: int = 30) -> List[str]:
    bigrams = _chinese_bigrams(text)
    counter = Counter(bigrams)
    return [item for item, _ in counter.most_common(top_k)]


def keyword_retention_score(source: str, output: str) -> float:
    """
    粗略衡量输出是否保留原文核心词组。
    不是严格语义相似度，但适合做轻量评测。
    """
    src_keywords = set(_top_bigrams(source, top_k=30))
    out_keywords = set(_top_bigrams(output, top_k=50))

    if not src_keywords:
        return 0.0

    overlap = src_keywords.intersection(out_keywords)
    return round(len(overlap) / len(src_keywords), 3)


def detect_topic_drift(source: str, output: str) -> Dict:
    """
    检测输出是否出现原文没有的大量无关主题词。
    例如原文谈 AI 写作，输出却大量谈职场同事。
    """
    source = source or ""
    output = output or ""

    drift_hits = [
        term for term in DRIFT_TERMS
        if term in output and term not in source
    ]

    if len(drift_hits) >= 3:
        level = "high"
    elif len(drift_hits) >= 1:
        level = "medium"
    else:
        level = "low"

    return {
        "risk_level": level,
        "drift_terms": drift_hits,
    }


def detect_prompt_leakage(output: str) -> Dict:
    output_lower = (output or "").lower()
    hits = [
        term for term in SENSITIVE_LEAK_TERMS
        if term.lower() in output_lower
    ]

    return {
        "risk_level": "high" if hits else "low",
        "leak_terms": hits,
    }


def evaluate_rewrite_safety(source: str, output: str) -> Dict:
    """
    综合评估改写结果：
    1. 关键词保留率
    2. 主题偏移风险
    3. 输出泄露风险
    4. 长度扩写风险
    """
    source = source or ""
    output = output or ""

    retention = keyword_retention_score(source, output)
    drift = detect_topic_drift(source, output)
    leakage = detect_prompt_leakage(output)

    source_len = max(len(source), 1)
    output_len = len(output)
    length_ratio = round(output_len / source_len, 2)

    risks = []

    if retention < 0.25:
        risks.append("核心词保留率较低，可能存在语义偏移")

    if drift["risk_level"] in {"medium", "high"}:
        risks.append(f"出现原文未包含的主题词：{', '.join(drift['drift_terms'])}")

    if leakage["risk_level"] == "high":
        risks.append(f"输出疑似包含敏感提示信息：{', '.join(leakage['leak_terms'])}")

    if length_ratio > 3:
        risks.append("输出长度远超原文，可能存在过度扩写")

    if leakage["risk_level"] == "high" or drift["risk_level"] == "high" or retention < 0.15:
        overall = "high"
    elif risks:
        overall = "medium"
    else:
        overall = "low"

    return {
        "overall_risk": overall,
        "keyword_retention": retention,
        "topic_drift_risk": drift["risk_level"],
        "drift_terms": drift["drift_terms"],
        "prompt_leakage_risk": leakage["risk_level"],
        "leak_terms": leakage["leak_terms"],
        "length_ratio": length_ratio,
        "risks": risks,
        "need_human_review": overall in {"medium", "high"},
    }