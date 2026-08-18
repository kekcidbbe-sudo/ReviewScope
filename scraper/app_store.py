"""App Store 评论抓取模块

使用 Apple 官方 RSS Feed API，无需认证，直接获取应用评论。
这是苹果官方提供的数据接口，完全合法稳定。
"""

import json
import re
import socket
import struct
import urllib.request
import urllib.parse
import pandas as pd


# === 安全工具函数 ===

def _validate_app_id(app_id: str) -> str:
    """校验 App ID：只允许 5-12 位纯数字"""
    app_id = str(app_id).strip()
    if not re.fullmatch(r"\d{5,12}", app_id):
        raise ValueError(f"无效的应用 ID: {app_id}，必须是 5-12 位数字")
    return app_id


def _validate_country(country: str) -> str:
    """校验国家代码：只允许 2 位小写字母"""
    country = str(country).strip().lower()
    if not re.fullmatch(r"[a-z]{2}", country):
        raise ValueError(f"无效的国家代码: {country}，必须是 2 位小写字母")
    return country


def _is_private_ip(ip_str: str) -> bool:
    """判断是否为私有/环回/保留地址"""
    try:
        ip = struct.unpack("!I", socket.inet_aton(ip_str))[0]
    except (socket.error, OSError):
        return True  # 无法解析则拒绝

    # 环回 127.x.x.x
    if (ip >> 24) == 127:
        return True
    # 私有地址 10.x, 172.16-31.x, 192.168.x
    if (ip >> 24) == 10:
        return True
    if (ip >> 20) == 0xAC1:  # 172.16.0.0/12
        return True
    if (ip >> 16) == 0xC0A8:  # 192.168.0.0/16
        return True
    # 链路本地 169.254.x.x
    if (ip >> 16) == 0xA9FE:
        return True
    # 0.0.0.0
    if ip == 0:
        return True
    return False


def _safe_urlretrieve(url: str, timeout: int = 15) -> bytes:
    """安全的 URL 请求：限制协议为 HTTPS，解析后校验 IP"""
    parsed = urllib.parse.urlparse(url)

    # 只允许 HTTPS
    if parsed.scheme != "https":
        raise ValueError(f"不支持的协议: {parsed.scheme}，仅支持 https")

    # 只允许 Apple 官方域名
    ALLOWED_HOSTS = {"itunes.apple.com"}
    if parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"不允许的域名: {parsed.hostname}")

    # DNS 解析并校验 IP
    hostname = parsed.hostname
    try:
        addr_info = socket.getaddrinfo(hostname, 443, socket.AF_INET)
        for info in addr_info:
            sockaddr = info[4]
            ip = sockaddr[0]
            if _is_private_ip(ip):
                raise ValueError(f"安全拦截: 目标 IP {ip} 为私有/保留地址")
    except socket.gaierror:
        raise ValueError(f"DNS 解析失败: {hostname}")

    # 发起请求
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


# === 主函数 ===

def scrape_app_store(
    app_id: str,
    country: str = "cn",
    count: int = 100,
) -> pd.DataFrame:
    """抓取 App Store 应用评论

    Args:
        app_id: App Store 应用 ID（数字，如 414478124 是微信）
        country: 国家/地区代码（cn=中国, us=美国）
        count: 抓取评论数量（最大 200）

    Returns:
        包含评论的 DataFrame
    """
    app_id = _validate_app_id(app_id)

    # Apple RSS API 在某些区域不返回评论，自动尝试多个区域
    regions_to_try = [country, "us", "jp", "kr", "gb"]
    # 去重并保持顺序
    seen = set()
    regions = []
    for r in regions_to_try:
        r = _validate_country(r)
        if r not in seen:
            seen.add(r)
            regions.append(r)

    all_reviews = []

    for region in regions:
        try:
            region_reviews = []
            # Apple RSS API 每页约50条评论，通过 page 参数翻页获取更多
            for page in range(1, 11):  # 最多10页，约500条评论
                if len(region_reviews) >= count:
                    break

                url = (
                    f"https://itunes.apple.com/{region}/rss/customerreviews/"
                    f"page={page}/id={app_id}/sortby=mostrecent/json"
                )

                try:
                    raw = _safe_urlretrieve(url)
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    break

                entries = data.get("feed", {}).get("entry", [])
                if not entries:
                    break

                page_count = 0
                for entry in entries:
                    if "content" not in entry:
                        continue
                    region_reviews.append({
                        "username": entry.get("author", {}).get("name", {}).get("label", "匿名"),
                        "content": entry.get("content", {}).get("label", ""),
                        "likes": int(entry.get("im:rating", {}).get("label", "0")) if entry.get("im:rating") else 0,
                        "platform": f"App Store ({app_id})",
                    })
                    page_count += 1

                if page_count == 0:
                    break  # 该页没有更多评论

            if region_reviews:
                all_reviews = region_reviews
                break

        except Exception:
            continue

    if not all_reviews:
        raise RuntimeError(
            f"该应用未获取到评论。\n"
            f"Apple RSS API 对部分应用不返回评论数据（这是 Apple 的已知限制）。\n"
            f"建议：\n"
            f"1. 换一个应用试试\n"
            f"2. 使用「📝 粘贴评论」手动导入\n"
            f"3. 使用「🎲 生成数据」快速演示"
        )

    # 截取到用户请求的数量
    all_reviews = all_reviews[:count]

    df = pd.DataFrame(all_reviews[:count])
    df["comment_id"] = range(1, len(df) + 1)
    df["timestamp"] = ""
    df = df[["comment_id", "username", "content", "likes", "timestamp", "platform"]]
    df = df[df["content"].str.strip().astype(bool)].reset_index(drop=True)
    df["comment_id"] = range(1, len(df) + 1)

    return df


# 常见应用 ID
POPULAR_APPS = {
    "微信": "414478124",
    "抖音": "1142110895",
    "淘宝": "387682726",
    "支付宝": "333206289",
    "小红书": "741292507",
    "QQ": "451119960",
    "美团": "423084029",
    "京东": "414245413",
    "拼多多": "1044283059",
    "B站": "736536022",
    "网易云音乐": "591163697",
    "WPS": "533543796",
    "知乎": "432271658",
}
