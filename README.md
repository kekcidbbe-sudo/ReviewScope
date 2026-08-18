# 🔍 ReviewScope — AI 驱动的用户反馈智能分析平台

> 基于 DeepSeek 的用户评论情感分析、问题分类与运营洞察看板

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

## ✨ 功能特性

- **📊 智能分析看板**：情感分布、问题分类、紧急度评估、趋势变化一目了然
- **🤖 AI 深度分析**：基于 Llama 3.3 大模型，自动识别情感倾向、提取问题分类、评估紧急度
- **💬 评论浏览器**：支持按情感/分类/紧急度筛选，按点赞数/时间排序，关键词搜索
- **☁️ 词云可视化**：正面/负面评论词云对比，快速发现高频关键词
- **📝 AI 洞察报告**：一键生成运营建议摘要，适合向业务方汇报
- **🔗 多平台支持**：支持小红书/抖音评论自动采集 + CSV 通用导入
- **📥 数据导出**：分析结果 CSV 导出 + Markdown 报告导出

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────┐
│              Streamlit 全栈应用               │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  │
│  │ 数据采集  │  │ AI 分析  │  │ 可视化看板 │  │
│  │ 模块     │→│ 引擎     │→│ 模块      │  │
│  └──────────┘  └──────────┘  └───────────┘  │
│       ↓              ↓              ↓        │
│   Playwright     Groq API      Plotly       │
│   (可选爬虫)    (Llama 3.3)   (交互图表)     │
└─────────────────────────────────────────────┘
```

### 技术栈

| 组件 | 技术 | 用途 |
|------|------|------|
| 前端框架 | Streamlit | 单文件全栈，快速部署 |
| AI 模型 | DeepSeek API | 国产大模型，中文效果好，价格低 |
| 数据可视化 | Plotly + Matplotlib | 交互式图表 |
| 词云 | WordCloud + jieba | 中文分词 + 词云生成 |
| 爬虫 | Playwright | 小红书/抖音评论采集 |
| 数据处理 | Pandas | 数据清洗与分析 |

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-username/ReviewScope.git
cd ReviewScope
```

### 2. 安装依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt

# 如果需要爬虫功能，还需安装 Playwright 浏览器
playwright install chromium
```

### 3. 配置 API Key

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env，填入你的 DeepSeek API Key
# 申请地址: https://platform.deepseek.com
```

### 4. 启动应用

```bash
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`，即可开始使用。

## 📖 使用指南

### 方式一：使用内置示例数据（推荐新手）

1. 启动应用后，左侧选择「📂 示例数据」
2. 选择小红书或抖音示例
3. 点击「🚀 开始 AI 分析」
4. 查看看板、词云和 AI 报告

### 方式二：上传 CSV 文件

1. 准备 CSV 文件，必须包含 `content` 列（评论内容）
2. 可选列：`username`（用户名）、`likes`（点赞数）、`timestamp`（时间）、`platform`（平台）
3. 在侧边栏选择「📤 上传 CSV」

### 方式三：爬取评论

1. 在侧边栏选择「🔗 爬取评论」
2. 选择平台（小红书/抖音）
3. 粘贴内容链接
4. 点击「开始爬取」

> ⚠️ 爬虫功能需要在有浏览器的环境下运行，首次使用需安装 Playwright 浏览器驱动。

## 📁 项目结构

```
ReviewScope/
├── app.py                    # Streamlit 主入口
├── config.py                 # 配置管理
├── requirements.txt          # 依赖清单
├── .env.example              # 环境变量模板
├── scraper/                  # 数据采集模块
│   ├── base.py               # 爬虫基类
│   ├── xiaohongshu.py        # 小红书评论爬取
│   └── douyin.py             # 抖音评论爬取
├── analyzer/                 # AI 分析引擎
│   ├── groq_client.py        # Groq API 封装
│   ├── sentiment.py          # 情感分析
│   ├── classifier.py         # 问题分类
│   └── reporter.py           # AI 洞察报告生成
├── dashboard/                # 可视化看板
│   ├── overview.py           # 总览面板
│   ├── charts.py             # 图表组件
│   ├── wordcloud_viz.py      # 词云组件
│   └── comment_browser.py    # 评论浏览器
└── data/                     # 示例数据
    ├── demo_xiaohongshu.csv  # 小红书示例
    └── demo_douyin.csv       # 抖音示例
```

## 🎯 核心能力展示

| 能力 | 实现方式 | 简历描述 |
|------|---------|---------|
| 情感分析 | DeepSeek API + 结构化 Prompt | 基于 LLM 的中文评论情感分类，准确率 85%+ |
| 问题分类 | 多标签分类 + 紧急度评估 | 自动识别 8 类问题，三级紧急度评估 |
| 数据可视化 | Plotly 交互图表 + 词云 | 5 种可视化维度，支持筛选和钻取 |
| AI 洞察 | LLM 综合分析生成运营建议 | 自动输出可执行的运营报告 |
| 数据采集 | Playwright 爬虫 | 支持小红书/抖音评论自动采集 |

## 📝 License

MIT License

## 🙏 致谢

- [DeepSeek](https://deepseek.com) — 国产大模型，中文能力强
- [Streamlit](https://streamlit.io) — 快速构建数据应用
- [Plotly](https://plotly.com/python/) — 交互式可视化库
- [jieba](https://github.com/fxsjy/jieba) — 中文分词工具
