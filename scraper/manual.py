"""手动输入评论模块

替代不可靠的网页爬虫，提供稳定的数据输入方式：
1. 手动粘贴评论文本
2. 从剪贴板批量粘贴
3. 生成示例数据
"""

import pandas as pd
from datetime import datetime, timedelta
import random


def parse_pasted_comments(text: str, platform: str = "用户反馈") -> pd.DataFrame:
    """将粘贴的文本解析为 DataFrame

    支持多种格式：
    - 每行一条评论（最简单）
    - 用数字序号开头的列表：1. xxx  2. xxx
    - 用 - 或 * 开头的列表：- xxx
    """
    lines = text.strip().split("\n")
    comments = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 去除序号前缀
        for prefix in ["1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "10.",
                       "1、", "2、", "3、", "4、", "5、", "6、", "7、", "8、", "9、", "10、",
                       "-", "•", "*", "·"]:
            if line.startswith(prefix):
                line = line[len(prefix):].strip()
                break

        if line:
            comments.append(line)

    if not comments:
        return pd.DataFrame()

    # 构造 DataFrame
    now = datetime.now()
    data = {
        "comment_id": range(1, len(comments) + 1),
        "username": [f"用户{i}" for i in range(1, len(comments) + 1)],
        "content": comments,
        "likes": [random.randint(0, 50) for _ in comments],
        "timestamp": [
            (now - timedelta(hours=random.randint(1, 168))).strftime("%Y-%m-%d %H:%M:%S")
            for _ in comments
        ],
        "platform": platform,
    }

    return pd.DataFrame(data)


def generate_demo_data(scenario: str = "app_feedback", count: int = 30) -> pd.DataFrame:
    """生成指定场景的示例评论数据"""

    scenarios = {
        "app_feedback": {
            "platform": "App Store",
            "positive": [
                "非常好用，界面简洁，操作流畅",
                "功能很全，满足我的所有需求",
                "更新后比之前好多了，好评",
                "客服态度很好，问题很快解决了",
                "推荐给朋友了，大家都说好用",
                "加载速度很快，不卡顿",
                "设计很漂亮，用着很舒服",
                "终于找到好用的 App 了",
                "已经用了半年，一直很稳定",
                "新功能很实用，开发者加油",
            ],
            "negative": [
                "广告太多了，严重影响体验",
                "更新后老是闪退，怎么解决",
                "加载太慢了，等半天出不来",
                "客服联系不上，问题没人管",
                "价格太贵了，性价比不高",
                "功能越来越少，体验变差了",
                "推送通知关不掉，很烦",
                "账号登录有问题，一直失败",
                "界面改版后反而不好用了",
                "内存占用太大，手机变卡",
            ],
            "neutral": [
                "还行吧，一般般",
                "用了几天，暂时没发现问题",
                "功能可以但界面可以更好",
                "中规中矩，没有特别好也没有特别差",
            ],
        },
        "ecommerce": {
            "platform": "电商平台",
            "positive": [
                "发货很快，包装也很好",
                "质量不错，和描述一致",
                "性价比很高，会回购",
                "客服很耐心，解答很详细",
                "优惠力度大，比实体店便宜很多",
                "物流给力，两天就到了",
                "商品质量好，朋友推荐买的",
                "售后处理及时，满意",
                "尺码标准，穿着很合适",
                "颜色好看，实物和图片一样",
            ],
            "negative": [
                "收到的商品有破损，质量有问题",
                "物流太慢了，等了一个星期",
                "和图片差距太大，货不对板",
                "客服态度差，问什么都不回",
                "退货流程太复杂，搞了半天",
                "尺寸不对，偏小很多",
                "价格虚高，打折后还是贵",
                "包装太简陋，东西都压坏了",
                "虚假宣传，根本没有说的效果",
                "退款迟迟不到账",
            ],
            "neutral": [
                "一般吧，不算好也不算差",
                "还能接受，凑合用",
                "商品还可以，就是物流慢了点",
            ],
        },
        "social_media": {
            "platform": "社交媒体",
            "positive": [
                "内容质量很高，学到很多东西",
                "社区氛围很好，大家很友好",
                "推荐算法很准，都是我喜欢的内容",
                "新功能很有趣，每天都想刷",
                "隐私保护做得好，用着放心",
                "视频质量清晰，播放流畅",
                "互动功能很多，和朋友一起玩很开心",
                "内容审核做得好，没有低俗内容",
                "界面设计简洁大方",
                "已推荐给身边所有人",
            ],
            "negative": [
                "算法推荐太单一，总是看到同类内容",
                "广告太多，刷十条有三条是广告",
                "加载越来越慢，占用内存大",
                "隐私泄露问题，收到骚扰信息",
                "内容审核不严，虚假信息太多",
                "推送通知太多了，关也关不完",
                "账号被限制了，不知道为什么",
                "新版本越来越难用",
                "举报功能形同虚设",
                "会员越来越贵，权益越来越少",
            ],
            "neutral": [
                "中规中矩，没有特别出彩的地方",
                "用着还行，但没有什么惊喜",
                "功能够用，但界面可以更好",
            ],
        },
    }

    scenario_data = scenarios.get(scenario, scenarios["app_feedback"])
    platform = scenario_data["platform"]

    # 按比例生成评论
    weight_map = {"positive": 4, "negative": 3, "neutral": 2}
    all_comments = []
    for sentiment in ["positive", "negative", "neutral"]:
        comments = scenario_data[sentiment]
        weight = weight_map[sentiment]
        selected = random.choices(comments, k=int(count * weight / 9))
        for c in selected:
            all_comments.append((c, sentiment))

    random.shuffle(all_comments)

    now = datetime.now()
    data = {
        "comment_id": range(1, len(all_comments) + 1),
        "username": [f"用户{random.randint(1000,9999)}" for _ in all_comments],
        "content": [c[0] for c in all_comments],
        "likes": [random.randint(0, 200) for _ in all_comments],
        "timestamp": [
            (now - timedelta(hours=random.randint(1, 168))).strftime("%Y-%m-%d %H:%M:%S")
            for _ in all_comments
        ],
        "platform": platform,
    }

    return pd.DataFrame(data)
