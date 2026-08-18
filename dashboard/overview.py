"""总览面板组件"""

import streamlit as st
import pandas as pd


def render_overview(df: pd.DataFrame):
    """渲染总览指标卡片"""
    st.subheader("📊 总览")

    # 计算指标
    total = len(df)
    sentiment_col = "sentiment" if "sentiment" in df.columns else None
    category_col = "categories" if "categories" in df.columns else None
    urgency_col = "urgency" if "urgency" in df.columns else None

    # 指标卡片行
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("总评论数", total)

    with col2:
        if sentiment_col:
            positive = len(df[df[sentiment_col] == "正面"])
            rate = f"{positive / total * 100:.1f}%" if total > 0 else "0%"
            st.metric("好评率", rate)
        else:
            st.metric("好评率", "待分析")

    with col3:
        if sentiment_col:
            negative = len(df[df[sentiment_col] == "负面"])
            st.metric("负面评论", negative)
        else:
            st.metric("负面评论", "待分析")

    with col4:
        if urgency_col:
            high_urgency = len(df[df[urgency_col] == "高"])
            st.metric("🔴 高紧急度", high_urgency)
        else:
            st.metric("高紧急度", "待分析")
