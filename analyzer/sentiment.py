"""情感分析模块"""

import json
from typing import Optional
from .groq_client import GroqClient
import config

SYSTEM_PROMPT = """你是用户评论情感分析专家。判断每条评论是正面、负面还是中性。

【负面】只要包含以下任何一项就判负面：
- 负面形容词：垃圾、差劲、烂、坑、骗、假、贵、慢、卡、丑、烦、恶心、垃圾
- 抱怨句式：太xx了、越来越xx、怎么这么xx、凭什么、为什么、有没有搞错
- 不满表达：失望、无语、后悔、不会再用、卸载、举报、投诉、退款
- 问题描述：闪退、崩溃、打不开、加载失败、无法使用

【正面】包含以下任何一项就判正面：
- 赞美：好用、推荐、棒、赞、喜欢、爱了、好评、满意、不错
- 推荐意愿：安利、分享给朋友、回购、必买

【中性】只有以下情况才判中性：
- 纯提问，不含情感倾向（如"请问有优惠吗？"）
- 客观陈述事实（如"今天更新了新版本"）

示例：
- "非常之垃圾的平台" → 负面（"垃圾"是负面词）
- "效率低" → 负面（描述问题）
- "广告多" → 负面（抱怨）
- "十分差劲不如拼多多" → 负面（"差劲"是负面词）
- "越升级越复杂" → 负面（不满）
- "价格有点贵" → 负面（抱怨价格）
- "今天天气不错" → 中性（与产品无关）
- "请问怎么退货？" → 中性（纯提问）

严格返回JSON：{"sentiment": "正面|负面|中性", "confidence": 0.9, "keywords": ["关键词"]}

评论内容："""

BATCH_SYSTEM_PROMPT = """你是用户评论情感分析专家。批量判断每条评论是正面、负面还是中性。

【负面关键词】垃圾、差劲、烂、坑、骗、假、贵、慢、卡、丑、烦、恶心、失望、无语、后悔、卸载、举报、投诉、退款、闪退、崩溃、广告多、效率低、不好用、越来越差、太xx了

【正面关键词】好用、推荐、棒、赞、喜欢、爱了、好评、满意、不错、安利、回购

【中性】纯提问或客观陈述，不含情感词

示例：{"text": "非常之垃圾", "sentiment": "负面"} {"text": "效率低", "sentiment": "负面"} {"text": "广告多", "sentiment": "负面"}

对每条评论提取 2-5 个关键词（名词或名词短语，如"客服态度"、"加载速度"、"价格"）。

【重要】不要输出任何解释、分析过程或思考内容。直接输出纯 JSON 数组，不要包含其他文字：
[{"id": 1, "sentiment": "正面", "confidence": 0.85, "keywords": ["关键词1"]}, ...]"""


class SentimentAnalyzer:
    """情感分析器"""

    def __init__(self, client: Optional[GroqClient] = None):
        self.client = client or GroqClient()

    def analyze_single(self, text: str) -> dict:
        """分析单条评论的情感"""
        result = self.client.chat_json(SYSTEM_PROMPT, f"评论内容：{text}")
        return {
            "sentiment": result.get("sentiment", "中性"),
            "confidence": float(result.get("confidence", 0.5)),
            "keywords": result.get("keywords", []),
        }

    def analyze_batch(self, comments: list[dict]) -> list[dict]:
        """批量分析评论情感

        Args:
            comments: 评论列表，每项需包含 "comment_id" 和 "content" 字段
        """
        if not comments:
            return []

        # 构造批量分析的 prompt
        lines = []
        for i, c in enumerate(comments):
            lines.append(f"[{i + 1}] (ID:{c['comment_id']}) {c['content']}")
        user_prompt = "\n".join(lines)

        result = self.client.chat_json(BATCH_SYSTEM_PROMPT, user_prompt)

        # 确保返回列表
        if isinstance(result, dict):
            result = [result]

        # 映射回原始 comment_id
        analyzed = []
        for i, item in enumerate(result):
            if i < len(comments):
                analyzed.append({
                    "comment_id": comments[i]["comment_id"],
                    "sentiment": item.get("sentiment", "中性"),
                    "confidence": float(item.get("confidence", 0.5)),
                    "keywords": item.get("keywords", []),
                })
        return analyzed
