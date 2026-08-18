"""ReviewScope 配置管理"""

import os
from dotenv import load_dotenv

load_dotenv()

# LLM 配置（用户自填，当前默认值为通义千问）
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-v3.2")
LLM_API_KEY = os.getenv("LLM_API_KEY", "") or os.getenv("DEEPSEEK_API_KEY", "")

# 分析参数
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "15"))
MAX_RETRIES = 3
RETRY_DELAY = 2

# 情感分类
SENTIMENT_LABELS = ["正面", "负面", "中性"]

# 问题分类标签
ISSUE_CATEGORIES = [
    "Bug/故障",
    "UI/UX体验",
    "性能问题",
    "价格/付费",
    "内容质量",
    "客服服务",
    "功能需求",
    "其他",
]

# 项目路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
