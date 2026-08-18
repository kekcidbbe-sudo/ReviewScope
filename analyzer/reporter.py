"""AI 洞察报告生成模块"""

from typing import Optional
from .groq_client import GroqClient

SYSTEM_PROMPT = """你是一位资深用户运营专家。根据以下用户反馈分析数据，生成一份简洁的运营洞察报告。

报告要求：
1. 用中文撰写
2. 包含：核心发现（2-3条）、主要问题（按严重程度排序）、运营建议（具体可执行）
3. 语言简洁专业，适合向业务方汇报
4. 总字数控制在 300-500 字"""


class InsightReporter:
    """AI 洞察报告生成器"""

    def __init__(self, client: Optional[GroqClient] = None):
        self.client = client or GroqClient()

    def generate_report(self, analysis_summary: dict) -> str:
        """根据分析摘要生成运营洞察报告

        Args:
            analysis_summary: 包含以下字段的字典：
                - total_comments: 总评论数
                - sentiment_distribution: 情感分布 {"正面": n, "负面": n, "中性": n}
                - top_categories: 主要问题类别及数量
                - urgent_issues: 紧急问题列表
                - common_keywords: 高频关键词
                - sample_negative: 典型负面评论（3-5条）
        """
        user_prompt = f"""分析数据如下：

总评论数：{analysis_summary.get('total_comments', 0)}

情感分布：
{self._format_dict(analysis_summary.get('sentiment_distribution', {}))}

主要问题类别（按数量排序）：
{self._format_dict(analysis_summary.get('top_categories', {}))}

紧急问题数量：{len(analysis_summary.get('urgent_issues', []))}
紧急问题详情：
{self._format_list(analysis_summary.get('urgent_issues', []))}

高频关键词：{', '.join(analysis_summary.get('common_keywords', []))}

典型负面评论：
{self._format_list(analysis_summary.get('sample_negative', []))}

请基于以上数据生成运营洞察报告。"""

        return self.client.chat(SYSTEM_PROMPT, user_prompt, temperature=0.3)

    @staticmethod
    def _format_dict(d: dict) -> str:
        return "\n".join(f"- {k}: {v}" for k, v in d.items())

    @staticmethod
    def _format_list(items: list) -> str:
        return "\n".join(f"- {item}" for item in items[:10])
