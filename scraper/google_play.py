"""Google Play 评论抓取模块

使用 google-play-scraper 库，无需 API Key，直接抓取应用商店评论。
"""

import pandas as pd
from datetime import datetime


def scrape_google_play(
    app_id: str,
    country: str = "cn",
    lang: str = "zh_CN",
    count: int = 100,
) -> pd.DataFrame:
    """抓取 Google Play 应用评论

    Args:
        app_id: 应用包名（如 com.tencent.mm 是微信）
        country: 国家/地区代码（cn=中国, us=美国）
        lang: 语言（zh_CN=中文, en=英文）
        count: 抓取评论数量（最大 400）

    Returns:
        包含评论的 DataFrame
    """
    from google_play_scraper import Sort, reviews

    # 自动尝试多个区域
    regions_to_try = [country, "us", "in", "jp", "kr"]
    seen = set()
    regions = []
    for r in regions_to_try:
        if r not in seen:
            seen.add(r)
            regions.append(r)

    result = []

    for region in regions:
        try:
            result, _ = reviews(
                app_id,
                lang=lang,
                country=region,
                sort=Sort.NEWEST,
                count=min(count, 400),
            )
            if result:
                break
        except Exception:
            continue

    if not result:
        raise RuntimeError(
            f"该应用在所有区域均未获取到评论。\n"
            f"可能原因：应用不在 Google Play 上架、区域限制、或包名不正确。\n"
            f"当前尝试区域: {', '.join(regions)}"
        )

    df = pd.DataFrame(result)

    # 标准化列名
    output = pd.DataFrame({
        "comment_id": range(1, len(df) + 1),
        "username": df.get("userName", pd.Series(["匿名"] * len(df))),
        "content": df.get("content", ""),
        "likes": df.get("thumbsUpCount", 0),
        "timestamp": df.get("at", pd.Series([datetime.now()] * len(df))).apply(
            lambda x: x.strftime("%Y-%m-%d %H:%M:%S") if hasattr(x, "strftime") else str(x)
        ),
        "platform": f"Google Play ({app_id})",
    })

    # 过滤空评论
    output = output[output["content"].str.strip().astype(bool)].reset_index(drop=True)
    output["comment_id"] = range(1, len(output) + 1)

    return output


# 常见应用包名
POPULAR_APPS = {
    "微信": "com.tencent.mm",
    "抖音": "com.ss.android.ugc.aweme",
    "淘宝": "com.taobao.taobao",
    "支付宝": "com.eg.android.AlipayGphone",
    "小红书": "com.xingin.xhs",
    "QQ": "com.tencent.mobileqq",
    "美团": "com.sankuai.meituan",
    "京东": "com.jingdong.app.mall",
    "拼多多": "com.xunmeng.pinduoduo",
    "B站": "tv.danmaku.bili",
    "网易云音乐": "com.netease.cloudmusic",
    "滴滴出行": "com.sdu.didi.psnger",
    "高德地图": "com.autonavi.minimap",
    "WPS": "cn.wps.moffice_eng",
    "知乎": "com.zhihu.android",
}
