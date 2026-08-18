"""评论浏览器组件"""

import streamlit as st
import pandas as pd


def render_comment_browser(df: pd.DataFrame):
    """渲染可筛选、排序的评论浏览器"""
    st.subheader("💬 评论浏览器")

    if df.empty:
        st.info("暂无评论数据")
        return

    # 筛选栏
    col1, col2, col3 = st.columns(3)

    with col1:
        # 情感筛选
        if "sentiment" in df.columns:
            sentiments = ["全部"] + df["sentiment"].unique().tolist()
            selected_sentiment = st.selectbox("情感筛选", sentiments)
        else:
            selected_sentiment = "全部"

    with col2:
        # 问题分类筛选
        if "categories" in df.columns:
            all_cats = set()
            for cats in df["categories"]:
                if isinstance(cats, list):
                    all_cats.update(cats)
                elif isinstance(cats, str):
                    all_cats.add(cats)
            categories = ["全部"] + sorted(all_cats)
            selected_category = st.selectbox("问题分类", categories)
        else:
            selected_category = "全部"

    with col3:
        # 紧急度筛选
        if "urgency" in df.columns:
            urgencies = ["全部"] + df["urgency"].unique().tolist()
            selected_urgency = st.selectbox("紧急度", urgencies)
        else:
            selected_urgency = "全部"

    # 搜索框
    search_keyword = st.text_input("🔍 搜索评论内容", "")

    # 应用筛选
    filtered = df.copy()

    if selected_sentiment != "全部" and "sentiment" in filtered.columns:
        filtered = filtered[filtered["sentiment"] == selected_sentiment]

    if selected_category != "全部" and "categories" in filtered.columns:
        mask = filtered["categories"].apply(
            lambda x: selected_category in x if isinstance(x, list) else selected_category in str(x)
        )
        filtered = filtered[mask]

    if selected_urgency != "全部" and "urgency" in filtered.columns:
        filtered = filtered[filtered["urgency"] == selected_urgency]

    if search_keyword and "content" in filtered.columns:
        filtered = filtered[filtered["content"].str.contains(search_keyword, na=False)]

    # 排序
    if "likes" in filtered.columns:
        sort_by = st.radio("排序方式", ["点赞数（高到低）", "时间（新到旧）"], horizontal=True)
        if "点赞" in sort_by:
            filtered = filtered.sort_values("likes", ascending=False)
        else:
            if "timestamp" in filtered.columns:
                filtered = filtered.sort_values("timestamp", ascending=False)

    # 显示结果统计
    st.caption(f"共 {len(filtered)} 条评论")

    # 显示评论列表
    display_columns = []
    column_config = {}

    if "content" in filtered.columns:
        display_columns.append("content")
        column_config["content"] = st.column_config.TextColumn("评论内容", width="large")

    if "sentiment" in filtered.columns:
        display_columns.append("sentiment")
        column_config["sentiment"] = st.column_config.TextColumn("情感", width="small")

    if "categories" in filtered.columns:
        display_columns.append("categories")
        column_config["categories"] = st.column_config.TextColumn("问题分类", width="medium")

    if "urgency" in filtered.columns:
        display_columns.append("urgency")
        column_config["urgency"] = st.column_config.TextColumn("紧急度", width="small")

    if "likes" in filtered.columns:
        display_columns.append("likes")
        column_config["likes"] = st.column_config.NumberColumn("点赞", width="small")

    if "timestamp" in filtered.columns:
        display_columns.append("timestamp")
        column_config["timestamp"] = st.column_config.TextColumn("时间", width="medium")

    if "username" in filtered.columns:
        display_columns.insert(0, "username")
        column_config["username"] = st.column_config.TextColumn("用户", width="small")

    if display_columns:
        st.dataframe(
            filtered[display_columns],
            column_config=column_config,
            use_container_width=True,
            hide_index=True,
            height=400,
        )
    else:
        st.dataframe(filtered, use_container_width=True, hide_index=True, height=400)
