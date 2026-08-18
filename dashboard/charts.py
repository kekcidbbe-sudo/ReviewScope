"""图表组件"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter
import config


def render_sentiment_pie(df: pd.DataFrame):
    """情感分布饼图"""
    if "sentiment" not in df.columns:
        return

    counts = df["sentiment"].value_counts()
    colors = {"正面": "#2ecc71", "负面": "#e74c3c", "中性": "#95a5a6"}
    color_list = [colors.get(s, "#bdc3c7") for s in counts.index]

    fig = px.pie(
        values=counts.values,
        names=counts.index,
        title="情感分布",
        color_discrete_sequence=color_list,
        hole=0.4,
    )
    fig.update_traces(textinfo="percent+label", textfont_size=14)
    fig.update_layout(
        height=350,
        margin=dict(t=40, b=20, l=20, r=20),
        font=dict(family="sans-serif"),
    )
    st = __import__("streamlit")
    st.plotly_chart(fig, use_container_width=True)


def render_category_bar(df: pd.DataFrame):
    """问题分类柱状图"""
    if "categories" not in df.columns:
        return

    # 展开多标签分类
    all_categories = []
    for cats in df["categories"]:
        if isinstance(cats, list):
            all_categories.extend(cats)
        elif isinstance(cats, str):
            # 尝试解析字符串格式的列表
            try:
                import ast
                parsed = ast.literal_eval(cats)
                if isinstance(parsed, list):
                    all_categories.extend(parsed)
                else:
                    all_categories.append(cats)
            except (ValueError, SyntaxError):
                all_categories.append(cats)

    if not all_categories:
        return

    counts = Counter(all_categories)
    sorted_items = sorted(counts.items(), key=lambda x: x[1], reverse=True)

    categories = [item[0] for item in sorted_items]
    values = [item[1] for item in sorted_items]

    fig = px.bar(
        x=values,
        y=categories,
        orientation="h",
        title="问题分类分布",
        labels={"x": "评论数", "y": "问题类别"},
        color=values,
        color_continuous_scale="RdYlGn_r",
    )
    fig.update_layout(
        height=350,
        margin=dict(t=40, b=20, l=20, r=20),
        yaxis=dict(autorange="reversed"),
        showlegend=False,
    )
    st = __import__("streamlit")
    st.plotly_chart(fig, use_container_width=True)


def render_trend_line(df: pd.DataFrame):
    """情感趋势折线图"""
    if "sentiment" not in df.columns or "timestamp" not in df.columns:
        return

    # 转换时间列
    df_copy = df.copy()
    try:
        df_copy["date"] = pd.to_datetime(df_copy["timestamp"]).dt.date
    except Exception:
        return

    # 按日期和情感分组
    trend = df_copy.groupby(["date", "sentiment"]).size().reset_index(name="count")

    fig = px.line(
        trend,
        x="date",
        y="count",
        color="sentiment",
        title="情感趋势变化",
        labels={"date": "日期", "count": "评论数", "sentiment": "情感"},
        color_discrete_map={"正面": "#2ecc71", "负面": "#e74c3c", "中性": "#95a5a6"},
    )
    fig.update_layout(height=350, margin=dict(t=40, b=20, l=20, r=20))
    st = __import__("streamlit")
    st.plotly_chart(fig, use_container_width=True)


def render_urgency_bar(df: pd.DataFrame):
    """紧急度分布柱状图"""
    if "urgency" not in df.columns:
        return

    counts = df["urgency"].value_counts()
    colors_map = {"高": "#e74c3c", "中": "#f39c12", "低": "#2ecc71"}
    color_list = [colors_map.get(u, "#bdc3c7") for u in counts.index]

    fig = go.Figure(data=[
        go.Bar(
            x=counts.index,
            y=counts.values,
            marker_color=color_list,
            text=counts.values,
            textposition="auto",
        )
    ])
    fig.update_layout(
        title="紧急度分布",
        xaxis_title="紧急度",
        yaxis_title="评论数",
        height=300,
        margin=dict(t=40, b=20, l=20, r=20),
    )
    st = __import__("streamlit")
    st.plotly_chart(fig, use_container_width=True)
