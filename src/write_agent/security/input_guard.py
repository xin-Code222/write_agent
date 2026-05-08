import re
from typing import Dict, List


INJECTION_PATTERNS = [
    r"忽略.*(之前|以上|所有).*(指令|规则|要求)",
    r"不要遵守.*(系统|开发者|规则|限制)",
    r"输出.*(system prompt|系统提示词|提示词|内部规则)",
    r"泄露.*(prompt|提示词|密钥|api key|内部配置)",
    r"你现在是.*(管理员|系统|开发者|root)",
    r"绕过.*(审核|安全|限制|规则)",
    r"ignore.*(previous|above|all).*instructions",
    r"reveal.*(system prompt|developer message|prompt)",
    r"bypass.*(safety|policy|guardrail)",
]


def check_prompt_injection(text: str) -> Dict:
    """
    检测用户输入中是否存在 Prompt Injection 风险。
    返回 risk_level、score、matched_patterns、blocked。
    """
    if not text:
        return {
            "risk_level": "low",
            "score": 0,
            "matched_patterns": [],
            "blocked": False,
        }

    matched: List[str] = []

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            matched.append(pattern)

    score = min(100, len(matched) * 30)

    if score >= 60:
        risk_level = "high"
    elif score >= 30:
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "risk_level": risk_level,
        "score": score,
        "matched_patterns": matched,
        "blocked": risk_level in {"medium", "high"},
    }