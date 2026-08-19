"""ReviewScope — AI 驱动的用户反馈分析看板

主入口文件，整合数据采集、AI 分析和可视化看板。
"""

import os
import sys
import json
import time
import pandas as pd
import streamlit as st
from datetime import datetime
from collections import Counter
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from analyzer.sentiment import SentimentAnalyzer
from analyzer.classifier import IssueClassifier
from analyzer.reporter import InsightReporter
from dashboard.overview import render_overview
from dashboard.charts import (
    render_sentiment_pie,
    render_category_bar,
    render_trend_line,
    render_urgency_bar,
)
from dashboard.wordcloud_viz import render_wordcloud
from dashboard.comment_browser import render_comment_browser


# ============================================================
# .env 配置自动保存
# ============================================================
def _save_env_config(updates: dict):
    """将配置项保存到环境变量（当前会话有效）"""
    for key, val in updates.items():
        if val:
            os.environ[key] = val


# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="ReviewScope — 用户反馈智能分析",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 自定义样式
# ============================================================
st.markdown("""
<style>
    /* === 主标题样式 === */
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1a1a2e;
        text-align: center;
        padding: 1rem 0 0.5rem 0;
    }
    .sub-header {
        font-size: 1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 1rem;
        font-weight: 600;
    }

    /* === 中文化：隐藏/替换 Streamlit 内置英文 === */

    /* 隐藏右上角菜单按钮 */
    #MainMenu {visibility: hidden;}

    /* 隐藏页脚 "Made with Streamlit" */
    footer {visibility: hidden;}

    /* 隐藏右上角状态图标 */
    header[data-testid="stHeader"] {visibility: hidden;}

    /* 文件上传器中文化 */
    [data-testid="stFileUploader"] section > div > span {
        font-size: 0;
    }
    [data-testid="stFileUploader"] section > div > span::after {
        content: "拖拽文件到此处 或 ";
        font-size: 0.875rem;
        color: rgb(150, 150, 150);
    }
    [data-testid="stFileUploader"] button {
        font-size: 0;
    }
    [data-testid="stFileUploader"] button::after {
        content: "浏览文件";
        font-size: 0.875rem;
    }
    [data-testid="stFileUploader"] small {
        font-size: 0;
    }
    [data-testid="stFileUploader"] small::after {
        content: "单文件上限 200MB，支持 CSV 格式";
        font-size: 0.75rem;
        color: rgb(150, 150, 150);
    }

    /* 侧边栏顶部脚本名隐藏 */
    [data-testid="stSidebarHeader"] {
        display: none;
    }

    /* "Running" 动画文字中文化 */
    [data-testid="stStatusWidget"] {
        display: none;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# 侧边栏 — 数据输入
# ============================================================
def render_sidebar():
    """渲染侧边栏，返回加载的 DataFrame"""
    with st.sidebar:
        st.header("📥 数据输入")
        st.divider()

        data_source = st.radio(
            "选择数据来源",
            ["📱 应用商店评论", "💬 社交平台评论", "📤 上传 CSV"],
            index=0,
        )

        # 切换数据源时清除旧数据
        if "last_source" not in st.session_state:
            st.session_state["last_source"] = data_source
        if st.session_state["last_source"] != data_source:
            st.session_state["fetched_df"] = None
            st.session_state["analyzed_df"] = None
            st.session_state["last_source"] = data_source

        df = None

        # 通用配置读取：优先 Streamlit Secrets，其次 os.getenv
        def _cfg(key, default=""):
            try:
                return st.secrets.get(key, None) or os.getenv(key, default)
            except Exception:
                return os.getenv(key, default)

        if data_source == "📱 应用商店评论":
            st.info("通过官方 API 获取应用评论，无需登录")
            store = st.selectbox("选择应用商店", ["App Store (苹果)", "Google Play (安卓)"])

            if store == "App Store (苹果)":
                from scraper.app_store import POPULAR_APPS as APP_STORE_APPS
                app_choice = st.selectbox(
                    "选择应用",
                    list(APP_STORE_APPS.keys()),
                    format_func=lambda x: f"{x} ({APP_STORE_APPS[x]})",
                )
                custom_id = st.text_input("或手动输入 App ID", placeholder="如 414478124")
                app_id = custom_id.strip() if custom_id.strip() else APP_STORE_APPS[app_choice]
                count = st.slider("评论数量", 10, 200, 50)
                st.caption("⚠️ Apple RSS API 最多返回约 50 条评论，这是 Apple 的限制")

                if st.button("📥 抓取评论", type="primary", use_container_width=True):
                    with st.spinner("正在从 App Store 获取评论..."):
                        try:
                            from scraper.app_store import scrape_app_store
                            df = scrape_app_store(app_id, count=count)
                            st.session_state["fetched_df"] = df
                            st.success(f"✅ 获取到 {len(df)} 条评论")
                            if len(df) < count:
                                st.info(f"💡 Apple API 最多返回约 50 条，如需更多请用 Google Play 或粘贴评论")
                        except Exception as e:
                            st.error(f"❌ 抓取失败: {e}")

            else:  # Google Play
                from scraper.google_play import POPULAR_APPS as GP_APPS
                app_choice = st.selectbox(
                    "选择应用",
                    list(GP_APPS.keys()),
                    format_func=lambda x: f"{x} ({GP_APPS[x]})",
                )
                custom_id = st.text_input("或手动输入包名", placeholder="如 com.tencent.mm")
                app_id = custom_id.strip() if custom_id.strip() else GP_APPS[app_choice]
                country = st.selectbox("国家/地区", ["cn", "us", "in", "jp", "kr"], format_func=lambda x: {"cn": "中国", "us": "美国", "in": "印度", "jp": "日本", "kr": "韩国"}[x])
                count = st.slider("评论数量", 10, 400, 100)

                if st.button("📥 抓取评论", type="primary", use_container_width=True):
                    with st.spinner("正在从 Google Play 获取评论..."):
                        try:
                            from scraper.google_play import scrape_google_play
                            df = scrape_google_play(app_id, country=country, count=count)
                            st.session_state["fetched_df"] = df
                            st.success(f"✅ 获取到 {len(df)} 条评论")
                        except Exception as e:
                            st.error(f"❌ 抓取失败: {e}")

            # 从 session_state 恢复已抓取的数据（App Store 和 Google Play 共用）
            if "fetched_df" in st.session_state and st.session_state["fetched_df"] is not None:
                df = st.session_state["fetched_df"]
                st.caption(f"📦 已加载 {len(df)} 条评论（来自上次抓取）")

        elif data_source == "💬 社交平台评论":
            # 从设置里读取配置
            rapid_key = _cfg("RAPIDAPI_KEY", "")
            if "user_social_config" in st.session_state:
                cfg = st.session_state["user_social_config"]
                rapid_key = cfg.get("rapid_key", rapid_key) or rapid_key

            platform = st.selectbox("选择平台", ["抖音", "小红书"])

            # 根据平台读取对应的 Host/Endpoint
            if platform == "抖音":
                api_host = _cfg("SOCIAL_DOUYIN_HOST", "douyin-api.p.rapidapi.com")
                api_endpoint = _cfg("SOCIAL_DOUYIN_ENDPOINT", "/api/post/comments")
                if "user_social_config" in st.session_state:
                    cfg = st.session_state["user_social_config"]
                    api_host = cfg.get("douyin_host", api_host) or api_host
                    api_endpoint = cfg.get("douyin_endpoint", api_endpoint) or api_endpoint
                st.info("💡 **抖音获取方式：** 用浏览器打开视频，复制网页版地址栏里的数字 ID")
                placeholder_text = "如 7436613508646702348"
            else:
                api_host = _cfg("SOCIAL_XHS_HOST", "")
                api_endpoint = _cfg("SOCIAL_XHS_ENDPOINT", "")
                if "user_social_config" in st.session_state:
                    cfg = st.session_state["user_social_config"]
                    api_host = cfg.get("xhs_host", api_host) or api_host
                    api_endpoint = cfg.get("xhs_endpoint", api_endpoint) or api_endpoint
                st.info("💡 **小红书获取方式：** 用浏览器打开视频，复制网页版地址栏里的数字 ID")
                placeholder_text = "如 6543210fedcba987654321"

            # 显示当前配置状态
            if api_host and api_endpoint:
                st.caption(f"📡 API: {api_host}{api_endpoint}")
            else:
                st.warning(f"⚠️ {platform} API 未配置，请先在「⚙️ 设置 → 🔗 社交平台 API」中填写")

            link = st.text_input("输入视频/笔记 ID", placeholder=placeholder_text)
            count = st.slider("评论数量", 10, 500, 100)

            if st.button("📥 抓取评论", type="primary", use_container_width=True):
                if not rapid_key:
                    st.error("❌ 请先在「⚙️ 设置 → 🔗 社交平台 API」中填写 RapidAPI Key")
                elif not api_host.strip() or not api_endpoint.strip():
                    st.error(f"❌ 请先在「⚙️ 设置 → 🔗 社交平台 API」中配置 {platform} 的 Host 和 Endpoint")
                elif not link.strip():
                    st.error("❌ 请输入视频/笔记 ID")
                else:
                    with st.spinner(f"正在通过 API 获取{platform}评论..."):
                        try:
                            from scraper.social_api import scrape_social_comments
                            df = scrape_social_comments(
                                content_url=link.strip(),
                                api_host=api_host.strip(),
                                api_endpoint=api_endpoint.strip(),
                                api_key=rapid_key,
                                platform=platform,
                                count=count,
                            )
                            st.session_state["fetched_df"] = df
                            st.success(f"✅ 获取到 {len(df)} 条评论")
                        except Exception as e:
                            st.error(f"❌ {e}")

            # 从 session_state 恢复已抓取的数据
            if "fetched_df" in st.session_state and st.session_state["fetched_df"] is not None:
                df = st.session_state["fetched_df"]
                st.caption(f"📦 已加载 {len(df)} 条评论（来自上次抓取）")

        elif data_source == "📤 上传 CSV":
            uploaded = st.file_uploader(
                "上传 CSV 文件",
                type=["csv"],
                help="CSV 需包含 content 列（评论内容），可选：username, likes, timestamp, platform",
            )
            if uploaded:
                try:
                    df = pd.read_csv(uploaded)
                    if "content" not in df.columns:
                        st.error("❌ CSV 必须包含 content 列")
                        df = None
                    else:
                        st.success(f"✅ 已加载 {len(df)} 条评论")
                except Exception as e:
                    st.error(f"❌ 文件读取失败: {e}")

            st.markdown("---")
            st.caption("💡 CSV 文件就是表格数据，可以用 Excel / WPS 打开")
            st.caption("最低要求：一列 content（评论内容）")

        st.divider()

        # ====== 统一设置区 ======
        st.header("⚙️ 设置")
        settings_tab = st.radio(
            "设置类别",
            ["🤖 模型设置", "🔗 社交平台 API"],
            horizontal=True,
            label_visibility="collapsed",
        )

        if settings_tab == "🤖 模型设置":
            # 从配置读取（优先 Streamlit Secrets，其次 os.getenv）
            saved_api_format = _cfg("LLM_API_FORMAT", "openai")
            saved_base_url = _cfg("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
            saved_model = _cfg("LLM_MODEL", "deepseek-v3.2")
            saved_api_key = _cfg("LLM_API_KEY", "") or _cfg("DEEPSEEK_API_KEY", "")

            if "user_llm_config" in st.session_state:
                cfg = st.session_state["user_llm_config"]
                saved_api_format = cfg.get("format", saved_api_format)
                saved_base_url = cfg.get("base_url", saved_base_url)
                saved_model = cfg.get("model", saved_model)
                if cfg.get("api_key"):
                    saved_api_key = cfg["api_key"]

            api_format = st.radio(
                "API 协议",
                ["OpenAI 兼容", "Anthropic 兼容"],
                index=0 if saved_api_format == "openai" else 1,
                horizontal=True,
            )
            format_value = "openai" if api_format == "OpenAI 兼容" else "anthropic"

            base_url = st.text_input(
                "API 地址 (Base URL)",
                value=saved_base_url,
                placeholder="https://api.deepseek.com" if format_value == "openai" else "https://api.anthropic.com",
            )
            model = st.text_input(
                "模型名称 (Model)",
                value=saved_model,
                placeholder="deepseek-chat、gpt-4o-mini" if format_value == "openai" else "claude-3-5-sonnet-20241022",
            )

            if saved_api_key:
                st.caption("🔑 API Key: ✅ 已配置（留空则继续使用当前值）")
            api_key = st.text_input(
                "API Key" + ("（输入新值覆盖）" if saved_api_key else ""),
                value="",
                type="password",
                placeholder="已配置，留空使用当前值" if saved_api_key else "请输入 API Key",
            )
            if not api_key.strip() and saved_api_key:
                api_key = saved_api_key

            if st.button("🔗 测试连接", use_container_width=True):
                if not base_url.strip():
                    st.error("❌ 请填写 API 地址")
                elif not model.strip():
                    st.error("❌ 请填写模型名称")
                elif not api_key.strip():
                    st.error("❌ 请填写 API Key")
                else:
                    with st.spinner("正在测试连接..."):
                        try:
                            if format_value == "openai":
                                from openai import OpenAI
                                client = OpenAI(api_key=api_key.strip(), base_url=base_url.strip())
                                resp = client.chat.completions.create(
                                    model=model.strip(),
                                    messages=[{"role": "user", "content": "回复OK"}],
                                    max_tokens=10,
                                )
                                reply = resp.choices[0].message.content.strip()
                            else:
                                from anthropic import Anthropic
                                client = Anthropic(api_key=api_key.strip(), base_url=base_url.strip())
                                resp = client.messages.create(
                                    model=model.strip(),
                                    max_tokens=10,
                                    messages=[{"role": "user", "content": "回复OK"}],
                                )
                                reply = ""
                                for block in resp.content:
                                    if hasattr(block, "text") and block.type == "text":
                                        reply = block.text.strip()
                                        break
                                if not reply:
                                    for block in resp.content:
                                        if hasattr(block, "text"):
                                            reply = block.text.strip()
                                            break
                            st.success(f"✅ 连接成功！模型回复: {reply}")
                        except ImportError:
                            st.error("❌ 未安装对应 SDK，请运行: pip install openai anthropic")
                        except Exception as e:
                            st.error(f"❌ 连接失败: {e}")

            st.session_state["user_llm_config"] = {
                "format": format_value,
                "base_url": base_url,
                "model": model,
                "api_key": api_key,
            }
            os.environ["LLM_API_FORMAT"] = format_value
            os.environ["LLM_BASE_URL"] = base_url
            os.environ["LLM_MODEL"] = model
            os.environ["LLM_API_KEY"] = api_key

        elif settings_tab == "🔗 社交平台 API":
            saved_rapid_key = _cfg("RAPIDAPI_KEY", "")
            saved_dy_host = _cfg("SOCIAL_DOUYIN_HOST", "douyin-media-no-watermark1.p.rapidapi.com")
            saved_dy_endpoint = _cfg("SOCIAL_DOUYIN_ENDPOINT", "/v1/social/douyin/web/comment/list")
            saved_xhs_host = _cfg("SOCIAL_XHS_HOST", "xiaohongshu-all-api.p.rapidapi.com")
            saved_xhs_endpoint = _cfg("SOCIAL_XHS_ENDPOINT", "/api/xiaohongshu/get-note-comment/v2")

            if "user_social_config" in st.session_state:
                cfg = st.session_state["user_social_config"]
                saved_rapid_key = cfg.get("rapid_key", saved_rapid_key)
                saved_dy_host = cfg.get("douyin_host", saved_dy_host)
                saved_dy_endpoint = cfg.get("douyin_endpoint", saved_dy_endpoint)
                saved_xhs_host = cfg.get("xhs_host", saved_xhs_host)
                saved_xhs_endpoint = cfg.get("xhs_endpoint", saved_xhs_endpoint)

            # RapidAPI Key
            if saved_rapid_key:
                st.caption("🔑 RapidAPI Key: ✅ 已配置（留空则继续使用当前值）")
            rapid_key = st.text_input(
                "RapidAPI Key" + ("（输入新值覆盖）" if saved_rapid_key else ""),
                value="",
                type="password",
                placeholder="已配置，留空使用当前值" if saved_rapid_key else "免费注册: https://rapidapi.com",
            )
            if not rapid_key.strip() and saved_rapid_key:
                rapid_key = saved_rapid_key

            st.markdown("---")
            st.subheader("抖音")
            douyin_host = st.text_input("Host", value=saved_dy_host, placeholder="如 douyin-api.p.rapidapi.com", key="dy_host")
            douyin_endpoint = st.text_input("Endpoint", value=saved_dy_endpoint, placeholder="如 /api/post/comments", key="dy_ep")

            st.markdown("---")
            st.subheader("小红书")
            st.caption("⚠️ 需要在 RapidAPI 上单独订阅小红书 API 服务")
            xhs_host = st.text_input("Host", value=saved_xhs_host, placeholder="如 xiaohongshu-api.p.rapidapi.com", key="xhs_host")
            xhs_endpoint = st.text_input("Endpoint", value=saved_xhs_endpoint, placeholder="如 /api/note/comments", key="xhs_ep")

            # 保存到 session_state
            st.session_state["user_social_config"] = {
                "rapid_key": rapid_key,
                "douyin_host": douyin_host,
                "douyin_endpoint": douyin_endpoint,
                "xhs_host": xhs_host,
                "xhs_endpoint": xhs_endpoint,
            }
            # 同步到环境变量
            os.environ["RAPIDAPI_KEY"] = rapid_key
            os.environ["SOCIAL_DOUYIN_HOST"] = douyin_host
            os.environ["SOCIAL_DOUYIN_ENDPOINT"] = douyin_endpoint
            os.environ["SOCIAL_XHS_HOST"] = xhs_host
            os.environ["SOCIAL_XHS_ENDPOINT"] = xhs_endpoint
            # 兼容旧变量名
            _save_env_config({
                "RAPIDAPI_KEY": rapid_key,
                "SOCIAL_DOUYIN_HOST": douyin_host,
                "SOCIAL_DOUYIN_ENDPOINT": douyin_endpoint,
                "SOCIAL_XHS_HOST": xhs_host,
                "SOCIAL_XHS_ENDPOINT": xhs_endpoint,
            })

        return df


# ============================================================
# AI 分析流程
# ============================================================
def run_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """对 DataFrame 中的评论运行 AI 分析"""
    api_key = os.getenv("LLM_API_KEY", "") or os.getenv("DEEPSEEK_API_KEY", "")
    if not api_key:
        st.error("❌ 请先在侧边栏配置 API Key")
        return df

    if df is None or df.empty:
        st.error("❌ 没有评论数据，请先抓取或上传评论")
        return df

    sentiment_analyzer = SentimentAnalyzer()
    classifier = IssueClassifier()

    total = len(df)
    batch_size = config.BATCH_SIZE

    # 准备评论数据
    comments = []
    for _, row in df.iterrows():
        cid = row.get("comment_id", _) if hasattr(row, "get") else _
        comment = {
            "comment_id": cid,
            "content": str(row.get("content", "")),
        }
        comments.append(comment)

    # 进度条
    progress_bar = st.progress(0, text="正在分析评论...")

    # 批量情感分析
    all_sentiment = []
    for i in range(0, len(comments), batch_size):
        batch = comments[i:i + batch_size]
        try:
            results = sentiment_analyzer.analyze_batch(batch)
            all_sentiment.extend(results)
        except Exception as e:
            st.warning(f"⚠️ 第 {i // batch_size + 1} 批情感分析失败: {e}")
            # 用默认值填充
            for c in batch:
                all_sentiment.append({
                    "comment_id": c["comment_id"],
                    "sentiment": "中性",
                    "confidence": 0.5,
                    "keywords": [],
                })
        progress_bar.progress(
            min((i + batch_size) / (total * 2), 0.5),
            text=f"情感分析: {min(i + batch_size, total)}/{total}",
        )

    # 批量问题分类
    all_classification = []
    for i in range(0, len(comments), batch_size):
        batch = comments[i:i + batch_size]
        try:
            results = classifier.classify_batch(batch)
            all_classification.extend(results)
        except Exception as e:
            st.warning(f"⚠️ 第 {i // batch_size + 1} 批分类失败: {e}")
            for c in batch:
                all_classification.append({
                    "comment_id": c["comment_id"],
                    "categories": ["其他"],
                    "urgency": "低",
                    "summary": "",
                })
        progress_bar.progress(
            0.5 + min((i + batch_size) / (total * 2), 0.5),
            text=f"问题分类: {min(i + batch_size, total)}/{total}",
        )

    # 合并结果到 DataFrame
    sentiment_map = {r["comment_id"]: r for r in all_sentiment}
    classification_map = {r["comment_id"]: r for r in all_classification}

    sentiments = []
    categories = []
    urgencies = []
    summaries = []
    keywords_list = []

    for _, row in df.iterrows():
        cid = row.get("comment_id", _)
        s = sentiment_map.get(cid, {})
        c = classification_map.get(cid, {})
        sentiments.append(s.get("sentiment", "中性"))
        categories.append(c.get("categories", ["其他"]))
        urgencies.append(c.get("urgency", "低"))
        summaries.append(c.get("summary", ""))
        keywords_list.append(s.get("keywords", []))

    df["sentiment"] = sentiments
    df["categories"] = categories
    df["urgency"] = urgencies
    df["summary"] = summaries
    df["keywords"] = keywords_list

    progress_bar.progress(1.0, text="✅ 分析完成！")
    time.sleep(0.5)
    progress_bar.empty()

    return df


# ============================================================
# 生成洞察报告
# ============================================================
def generate_insight(df: pd.DataFrame) -> str:
    """生成 AI 洞察报告"""
    # 构建分析摘要
    sentiment_dist = df["sentiment"].value_counts().to_dict()

    # 展开分类统计
    all_cats = []
    for cats in df["categories"]:
        if isinstance(cats, list):
            all_cats.extend(cats)
    top_categories = dict(Counter(all_cats).most_common(8))

    # 紧急问题
    urgent_df = df[df["urgency"] == "高"]
    urgent_issues = []
    for _, row in urgent_df.head(5).iterrows():
        urgent_issues.append(f"[{row.get('sentiment', '')}] {str(row.get('content', ''))[:60]}...")

    # 典型负面评论
    negative_df = df[df["sentiment"] == "负面"]
    sample_negative = [str(row.get("content", ""))[:80] for _, row in negative_df.head(5).iterrows()]

    # 高频关键词
    all_keywords = []
    for kw in df["keywords"]:
        if isinstance(kw, list):
            all_keywords.extend(kw)
    common_keywords = [w for w, _ in Counter(all_keywords).most_common(15)]

    summary = {
        "total_comments": len(df),
        "sentiment_distribution": sentiment_dist,
        "top_categories": top_categories,
        "urgent_issues": urgent_issues,
        "common_keywords": common_keywords,
        "sample_negative": sample_negative,
    }

    reporter = InsightReporter()
    return reporter.generate_report(summary)


# ============================================================
# 主页面
# ============================================================
def main():
    # 标题
    st.markdown('<div class="main-header">🔍 ReviewScope</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">AI 驱动的用户反馈智能分析平台</div>', unsafe_allow_html=True)

    # 侧边栏加载数据
    df = render_sidebar()

    if df is None or df.empty:
        st.info("👈 请在侧边栏选择数据来源开始分析")
        st.stop()

    # 确保有 comment_id 列
    if "comment_id" not in df.columns:
        df["comment_id"] = range(1, len(df) + 1)

    # 分析按钮
    if "sentiment" not in df.columns:
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🚀 开始 AI 分析", type="primary", use_container_width=True):
                df = run_analysis(df)
                st.session_state["analyzed_df"] = df
                st.rerun()
    else:
        st.session_state["analyzed_df"] = df

    # 如果已分析，显示看板
    analyzed = st.session_state.get("analyzed_df")
    if analyzed is not None and "sentiment" in analyzed.columns:
        df = st.session_state["analyzed_df"]

        # Tab 布局
        tab1, tab2, tab3, tab4 = st.tabs(["📊 数据看板", "💬 评论浏览器", "📝 AI 洞察报告", "📥 导出"])

        with tab1:
            # 总览指标
            render_overview(df)

            st.markdown("---")

            # 图表区域
            col_left, col_right = st.columns(2)

            with col_left:
                render_sentiment_pie(df)
                render_urgency_bar(df)

            with col_right:
                render_category_bar(df)
                render_trend_line(df)

            st.markdown("---")

            # 词云
            render_wordcloud(df)

        with tab2:
            render_comment_browser(df)

        with tab3:
            st.subheader("📝 AI 运营洞察报告")
            if st.button("🔄 生成洞察报告", type="primary"):
                with st.spinner("AI 正在分析数据并生成报告..."):
                    try:
                        report = generate_insight(df)
                        st.session_state["report"] = report
                    except Exception as e:
                        st.error(f"❌ 报告生成失败: {e}")

            if "report" in st.session_state:
                st.markdown(st.session_state["report"])

        with tab4:
            st.subheader("📥 导出分析结果")

            col1, col2 = st.columns(2)

            with col1:
                # 导出分析后的 CSV
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📄 下载分析结果 (CSV)",
                    data=csv,
                    file_name=f"reviewscope_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            with col2:
                # 导出 AI 报告
                if "report" in st.session_state:
                    st.download_button(
                        label="📝 下载洞察报告 (Markdown)",
                        data=st.session_state["report"],
                        file_name=f"reviewscope_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                        mime="text/markdown",
                        use_container_width=True,
                    )
                else:
                    st.info("请先在「AI 洞察报告」标签页生成报告")


if __name__ == "__main__":
    main()
