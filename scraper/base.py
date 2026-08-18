"""爬虫基类"""

from abc import ABC, abstractmethod
from typing import Optional
import pandas as pd


class BaseScraper(ABC):
    """评论爬虫基类"""

    PLATFORM_NAME: str = "unknown"

    def __init__(self, headless: bool = True):
        self.headless = headless

    @abstractmethod
    async def scrape_comments(self, url: str, max_comments: int = 100) -> pd.DataFrame:
        """爬取评论

        Args:
            url: 内容页面 URL
            max_comments: 最大评论数

        Returns:
            DataFrame，包含列：comment_id, username, content, likes, timestamp, platform
        """
        pass

    def _normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化 DataFrame 列名和格式"""
        required_columns = ["comment_id", "username", "content", "likes", "timestamp", "platform"]
        for col in required_columns:
            if col not in df.columns:
                if col == "comment_id":
                    df[col] = range(1, len(df) + 1)
                elif col == "platform":
                    df[col] = self.PLATFORM_NAME
                elif col == "likes":
                    df[col] = 0
                elif col == "username":
                    df[col] = "匿名用户"
                elif col == "timestamp":
                    df[col] = ""
        return df
