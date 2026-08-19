"""词云可视化组件"""

import pandas as pd
import jieba
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import streamlit as st
import os
import config


# 中文停用词（扩展版）
STOP_WORDS = set([
    # 代词/虚词
    "的", "了", "是", "在", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "他", "她", "它", "吗", "吧", "啊",
    "呢", "嗯", "哦", "哈", "呀", "啦", "嘛", "哎", "唉", "么", "什么",
    "这个", "那个", "怎么", "那么", "这么", "可以", "但是", "但", "还",
    "而且", "如果", "因为", "所以", "虽然", "不过", "还是", "已经", "真的",
    "太", "比较", "真", "确实", "有点", "一些", "觉得", "感觉", "用",
    "被", "从", "把", "对", "让", "给", "跟", "能", "想", "做", "该",
    "应该", "需要", "没", "别", "更", "最", "再", "又", "才", "只",
    "就是", "不是", "都是", "好吧", "然后", "之后", "以后", "之前",
    # 常见口语/无意义词
    "哈哈", "嘻嘻", "呜呜", "嘿嘿", "啊啊", "emmm", "哈哈哈", "嘿嘿嘿",
    "怎么样", "什么时候", "有没有", "能不能", "会不会", "是不是",
    "其实", "反正", "感觉", "觉得", "希望", "应该", "可能", "大概",
    "一下", "一些", "很多", "非常", "特别", "完全", "几乎", "简直",
    # 表情/符号
    "捂脸", "笑脸", "哭脸", "黑脸", "钱", "狗头", "手动", "微笑",
    "破涕", "笑哭", "裂开", "大笑", "惊讶", "点赞", "比心",
    # 数字/型号（评论中常见的无意义高频词）
    "18", "17", "16", "15", "14", "13", "12", "11", "10", "20",
    "18pm", "17pm", "16pm", "15pm",
])


def _get_font_path() -> str:
    """获取中文字体路径（自动下载）"""
    import urllib.request

    # macOS 字体
    for font in [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    ]:
        if os.path.exists(font):
            return font

    # Linux 字体
    for font in [
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]:
        if os.path.exists(font):
            return font

    # 自动下载中文字体（Streamlit Cloud 环境）
    font_url = "https://github.com/googlefonts/noto-cjk/raw/main/Sans/Variable/OTC/NotoSansCJK-VF.otf.ttc"
    font_dir = os.path.expanduser("~/.fonts")
    font_path = os.path.join(font_dir, "NotoSansCJK.ttc")
    if not os.path.exists(font_path):
        try:
            os.makedirs(font_dir, exist_ok=True)
            urllib.request.urlretrieve(font_url, font_path)
        except Exception:
            # 备用字体：思源黑体
            try:
                backup_url = "https://raw.githubusercontent.com/adobe-fonts/source-han-sans/release/Variable/OTC/SubsetOTF/CN/SourceHanSansCN-VF.otf"
                urllib.request.urlretrieve(backup_url, font_path)
            except Exception:
                pass

    return font_path if os.path.exists(font_path) else ""


def _tokenize(texts: list[str]) -> list[str]:
    """中文分词并过滤停用词"""
    import re
    words = []
    for text in texts:
        text = str(text)
        # 去除 URL、表情符号、特殊字符
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'[\U00010000-\U0010ffff]', '', text)  # emoji
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', ' ', text)  # 只保留中英文数字

        tokens = jieba.cut(text)
        for w in tokens:
            w = w.strip()
            # 过滤：长度>1、不在停用词、不是纯数字、不是单个字母
            if (len(w) > 1
                and w not in STOP_WORDS
                and not w.isdigit()
                and not re.fullmatch(r'[a-zA-Z]', w)
                and len(set(w)) > 1):  # 去除重复字符（如"啊啊啊"）
                words.append(w)
    return words


def render_wordcloud(df: pd.DataFrame):
    """渲染正面/负面评论词云"""
    if "content" not in df.columns or "sentiment" not in df.columns:
        st.info("需要先完成情感分析才能生成词云")
        return

    font_path = _get_font_path()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🟢 正面评论词云")
        positive_texts = df[df["sentiment"] == "正面"]["content"].tolist()
        if positive_texts:
            _render_single_wordcloud(positive_texts, font_path, "Greens")
        else:
            st.info("暂无正面评论")

    with col2:
        st.subheader("🔴 负面评论词云")
        negative_texts = df[df["sentiment"] == "负面"]["content"].tolist()
        if negative_texts:
            _render_single_wordcloud(negative_texts, font_path, "Reds")
        else:
            st.info("暂无负面评论")


def _render_single_wordcloud(texts: list[str], font_path: str, colormap: str):
    """渲染单个词云"""
    words = _tokenize(texts)
    if not words:
        st.info("评论内容过少，无法生成词云")
        return

    word_freq = Counter(words)
    top_words = dict(word_freq.most_common(80))

    wc = WordCloud(
        font_path=font_path or None,
        width=600,
        height=400,
        background_color="white",
        colormap=colormap,
        max_words=80,
        max_font_size=100,
        min_font_size=12,
        collocations=False,
    )
    wc.generate_from_frequencies(top_words)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    plt.tight_layout(pad=0)
    st.pyplot(fig)
    plt.close(fig)
