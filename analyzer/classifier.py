"""问题分类模块"""

from typing import Optional
from .groq_client import GroqClient
import config

SYSTEM_PROMPT = """你是资深用户运营专家，对用户评论进行问题分类和紧急度评估。

分类规则（根据评论实际内容判断，可多选）：
- Bug/故障：应用崩溃、闪退、报错、功能异常、无法使用
- UI/UX体验：界面设计丑、操作不方便、交互不流畅、改版不好用
- 性能问题：卡顿、加载慢、耗电、占内存、发热
- 价格/付费：太贵、降价、退款、性价比、收费、会员
- 内容质量：推荐不准、内容差、虚假信息、低俗、审核不严
- 客服服务：客服态度差、回复慢、售后不好、没人管
- 功能需求：建议新功能、希望改进、缺少某功能
- 其他：纯讨论、无明确问题指向

紧急度判断：
- 高：数据丢失、资金问题、严重Bug、强烈不满情绪、影响核心功能
- 中：影响日常体验但有替代方案、一般性投诉
- 低：建议类、轻微不便、纯讨论、正面评论

严格以 JSON 格式返回：
{"categories": ["Bug/故障"], "urgency": "高", "summary": "一句话摘要"}"""

BATCH_SYSTEM_PROMPT = """你是资深用户运营专家，批量对用户评论进行问题分类和紧急度评估。

分类规则（根据实际内容判断，可多选）：
- Bug/故障：崩溃、闪退、报错、功能异常
- UI/UX体验：界面、操作、交互体验问题
- 性能问题：卡顿、慢、耗电、占内存
- 价格/付费：价格、退款、收费、性价比
- 内容质量：推荐不准、虚假信息、审核
- 客服服务：客服态度、售后、回复慢
- 功能需求：建议新功能、希望改进
- 其他：纯讨论、无明确问题

紧急度：高（严重问题）、中（影响体验）、低（轻微/建议/正面）

【重要】不要输出任何解释、分析过程或思考内容。直接输出纯 JSON 数组：
[{"id": 1, "categories": ["Bug/故障"], "urgency": "高", "summary": "摘要"}, ...]"""


class IssueClassifier:
    """问题分类器"""

    def __init__(self, client: Optional[GroqClient] = None):
        self.client = client or GroqClient()

    def classify_single(self, text: str) -> dict:
        """对单条评论进行分类"""
        result = self.client.chat_json(SYSTEM_PROMPT, f"评论内容：{text}")
        return {
            "categories": result.get("categories", ["其他"]),
            "urgency": result.get("urgency", "低"),
            "summary": result.get("summary", ""),
        }

    def classify_batch(self, comments: list[dict]) -> list[dict]:
        """批量分类评论

        Args:
            comments: 评论列表，每项需包含 "comment_id" 和 "content" 字段
        """
        if not comments:
            return []

        lines = []
        for i, c in enumerate(comments):
            lines.append(f"[{i + 1}] (ID:{c['comment_id']}) {c['content']}")
        user_prompt = "\n".join(lines)

        result = self.client.chat_json(BATCH_SYSTEM_PROMPT, user_prompt)

        if isinstance(result, dict):
            result = [result]

        classified = []
        for i, item in enumerate(result):
            if i < len(comments):
                classified.append({
                    "comment_id": comments[i]["comment_id"],
                    "categories": item.get("categories", ["其他"]),
                    "urgency": item.get("urgency", "低"),
                    "summary": item.get("summary", ""),
                })
        return classified
