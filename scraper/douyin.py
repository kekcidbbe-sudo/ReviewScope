"""抖音评论爬取模块

基于 Playwright 实现，需要用户手动登录抖音。
"""

import asyncio
import pandas as pd
from datetime import datetime
from typing import Optional
from .base import BaseScraper


class DouyinScraper(BaseScraper):
    """抖音评论爬虫"""

    PLATFORM_NAME = "抖音"

    async def scrape_comments(self, url: str, max_comments: int = 100) -> pd.DataFrame:
        """爬取抖音视频的评论

        Args:
            url: 抖音视频 URL（如 https://www.douyin.com/video/xxx）
            max_comments: 最大评论数
        """
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise ImportError("请先安装 playwright: pip install playwright && playwright install chromium")

        comments = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
            )
            page = await context.new_page()

            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(3000)

                # 滚动评论区加载更多
                comment_container = await page.query_selector('[class*="comment"], [class*="CommentContainer"]')
                if comment_container:
                    for _ in range(max_comments // 10 + 1):
                        await comment_container.evaluate("el => el.scrollTop = el.scrollHeight")
                        await page.wait_for_timeout(1500)
                else:
                    # 备用：滚动整个页面
                    for _ in range(max_comments // 10 + 1):
                        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        await page.wait_for_timeout(1500)

                # 提取评论
                comment_elements = await page.query_selector_all('[class*="comment-item"], [class*="CommentItem"]')

                for i, elem in enumerate(comment_elements[:max_comments]):
                    try:
                        username_elem = await elem.query_selector('[class*="name"], [class*="nickname"]')
                        username = await username_elem.inner_text() if username_elem else "匿名用户"

                        content_elem = await elem.query_selector('[class*="content"], [class*="text"]')
                        content = await content_elem.inner_text() if content_elem else ""

                        likes_elem = await elem.query_selector('[class*="like-count"], [class*="digg"]')
                        likes_text = await likes_elem.inner_text() if likes_elem else "0"
                        likes = int("".join(filter(str.isdigit, likes_text)) or "0")

                        time_elem = await elem.query_selector('[class*="time"], [class*="date"]')
                        timestamp = await time_elem.inner_text() if time_elem else ""

                        if content.strip():
                            comments.append({
                                "comment_id": i + 1,
                                "username": username.strip(),
                                "content": content.strip(),
                                "likes": likes,
                                "timestamp": timestamp,
                                "platform": self.PLATFORM_NAME,
                            })
                    except Exception:
                        continue

            finally:
                await browser.close()

        df = pd.DataFrame(comments)
        return self._normalize_dataframe(df)


# 同步入口函数
def scrape_douyin(url: str, max_comments: int = 100, headless: bool = True) -> pd.DataFrame:
    """同步爬取抖音评论"""
    scraper = DouyinScraper(headless=headless)
    return asyncio.run(scraper.scrape_comments(url, max_comments))
