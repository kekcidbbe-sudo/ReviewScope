"""数据输入模块

支持多种评论数据导入方式：
- 手动粘贴评论
- CSV 文件上传
- 生成模拟数据
"""

from .manual import parse_pasted_comments, generate_demo_data

__all__ = ["parse_pasted_comments", "generate_demo_data"]
