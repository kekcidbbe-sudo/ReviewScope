"""社交媒体评论抓取模块

通过第三方 API 服务获取抖音/小红书等平台的评论。
支持 RapidAPI 上的任何数据服务，用户自行配置 API 地址和参数。

使用方式：
1. 去 https://rapidapi.com 搜索平台对应的 API 服务
2. 订阅免费套餐，获取 API Key
3. 在侧边栏填写 API Host 和 Endpoint
4. 粘贴内容链接，一键抓取
"""

import json
import re
import socket
import struct
import urllib.request
import urllib.parse
import urllib.error
import pandas as pd


# === 安全工具 ===

def _is_private_ip(ip_str: str) -> bool:
    """判断是否为私有/环回/保留地址"""
    try:
        ip = struct.unpack("!I", socket.inet_aton(ip_str))[0]
    except (socket.error, OSError):
        return True
    if (ip >> 24) == 127:       # 127.x.x.x 环回
        return True
    if (ip >> 24) == 10:        # 10.x.x.x 私有
        return True
    if (ip >> 20) == 0xAC1:     # 172.16-31.x.x 私有
        return True
    if (ip >> 16) == 0xC0A8:    # 192.168.x.x 私有
        return True
    if (ip >> 16) == 0xA9FE:    # 169.254.x.x 链路本地
        return True
    if ip == 0:
        return True
    return False


def _safe_request(url: str, headers: dict, timeout: int = 30) -> bytes:
    """安全的 HTTP 请求：限制协议为 https，校验目标 IP"""
    parsed = urllib.parse.urlparse(url)

    if parsed.scheme not in ("https", "http"):
        raise ValueError(f"不支持的协议: {parsed.scheme}")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("无效的 URL")

    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        raise ValueError("不允许访问本地地址")

    # DNS 解析并校验 IP
    try:
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if _is_private_ip(ip):
                raise ValueError(f"安全拦截: 目标 IP {ip} 为私有/保留地址")
    except socket.gaierror:
        raise ValueError(f"DNS 解析失败: {hostname}")

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _format_timestamp(ts) -> str:
    """将各种时间戳转换为可读日期"""
    if not ts:
        return ""
    try:
        ts_num = int(ts)
        if ts_num > 1000000000000:  # 毫秒级
            ts_num = ts_num // 1000
        if ts_num > 1000000000:  # 秒级
            from datetime import datetime, timezone, timedelta
            dt = datetime.fromtimestamp(ts_num, tz=timezone(timedelta(hours=8)))
            return dt.strftime("%m-%d %H:%M")
    except (ValueError, TypeError, OSError):
        pass
    return str(ts)


# === 主函数 ===

def scrape_social_comments(
    content_url: str,
    api_host: str,
    api_endpoint: str,
    api_key: str,
    platform: str = "社交平台",
    count: int = 50,
) -> pd.DataFrame:
    """通过配置化的 API 获取社交平台评论（支持自动分页）

    Args:
        content_url: 内容链接（视频/笔记 URL）
        api_host: API 服务域名（如 xxx.p.rapidapi.com）
        api_endpoint: API 路径（如 /api/post/comments）
        api_key: API 密钥
        platform: 平台名称（用于标记）
        count: 评论数量

    Returns:
        评论 DataFrame
    """
    content_id = _extract_content_id(content_url, platform)
    if not content_id:
        raise ValueError(
            f"无法从链接中提取内容 ID: {content_url}\n"
            f"支持格式：\n"
            f"  抖音: https://www.douyin.com/video/xxx\n"
            f"  小红书: https://www.xiaohongshu.com/explore/xxx"
        )

    # 构造基础 URL
    api_host = api_host.strip().rstrip("/")
    api_endpoint = api_endpoint.strip()

    if not api_host.startswith("http"):
        api_host = "https://" + api_host

    base_url = f"{api_host}{api_endpoint}"
    if "{id}" in base_url:
        base_url = base_url.replace("{id}", content_id)
    else:
        # 根据平台追加参数
        param_name = "note_id" if platform == "小红书" else "video_id"
        separator = "&" if "?" in base_url else "?"
        base_url += f"{separator}{param_name}={content_id}"

    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": api_host.replace("https://", "").replace("http://", ""),
        "User-Agent": "ReviewScope/1.0",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

    # 检测是否使用 POST 请求（某些 API 需要 POST + JSON body）
    use_post = "comment/list" in api_endpoint or "comment" in api_endpoint

    # 分页获取评论
    all_comments = []
    cursor = "0"
    max_pages = 10
    page_size = min(count, 20)  # 每页最多20条

    for page in range(max_pages):
        if len(all_comments) >= count:
            break

        try:
            if use_post:
                # POST 请求：参数放在 JSON body 里
                body = json.dumps({"id": content_id, "count": min(count, 20), "cursor": cursor})
                req = urllib.request.Request(
                    base_url,
                    data=body.encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    raw = resp.read()
            else:
                # GET 请求：参数放在 URL 里
                separator = "&" if "?" in base_url else "?"
                page_url = base_url
                if "count=" not in page_url and "pageSize=" not in page_url:
                    page_url += f"{separator}count={page_size}"
                if page > 0:
                    page_url += f"&cursor={cursor}"
                raw = _safe_request(page_url, headers=headers)

            data = json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"API 返回错误 (HTTP {e.code}): {body}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"网络连接失败: {e.reason}")
        except json.JSONDecodeError:
            raise RuntimeError("API 返回的数据不是 JSON 格式")

        # 解析当前页
        items = _find_comments_list(data)
        if not items:
            break

        for item in items:
            if len(all_comments) >= count:
                break
            content = (
                item.get("content") or item.get("text")
                or item.get("comment") or item.get("message") or ""
            )
            if not str(content).strip():
                continue

            username = (
                item.get("username") or item.get("nickname")
                or _extract_nested(item, ["user", "nickname"])
                or "匿名用户"
            )
            likes = (
                item.get("likes") or item.get("like_count")
                or item.get("digg_count") or 0
            )
            timestamp = _format_timestamp(
                item.get("timestamp") or item.get("create_time")
                or item.get("created_at") or ""
            )

            all_comments.append({
                "username": str(username),
                "content": str(content).strip(),
                "likes": int(likes) if str(likes).isdigit() else 0,
                "timestamp": str(timestamp),
                "platform": platform,
            })

        if len(all_comments) >= count:
            break

        # 获取下一页游标
        next_cursor = (
            data.get("cursor")
            or data.get("max_cursor")
            or data.get("next_cursor")
        )
        has_more = data.get("has_more", 0)

        if not has_more or not next_cursor or str(next_cursor) == cursor:
            break
        cursor = str(next_cursor)

    if not all_comments:
        raise ValueError("未获取到任何评论，请检查链接是否正确")

    df = pd.DataFrame(all_comments)
    df["comment_id"] = range(1, len(df) + 1)
    return df


def _extract_content_id(url: str, platform: str) -> str:
    """从链接或分享文本中提取内容 ID

    支持格式：
    - 直接链接: https://www.douyin.com/video/7312345678901234567
    - 短链接: https://v.douyin.com/lat8civMJzM/
    - 分享文本: 3.05 SYM:/ ... https://v.douyin.com/xxx ... 复制此链接
    - 小红书: https://www.xiaohongshu.com/explore/xxx
    - 纯 ID: 7312345678901234567
    """
    text = url.strip()

    # 1. 直接链接匹配（优先）
    for p in [r"douyin\.com/video/(\d+)", r"douyin\.com/note/(\d+)"]:
        m = re.search(p, text)
        if m:
            return m.group(1)

    for p in [r"xiaohongshu\.com/explore/([a-f0-9]+)", r"xiaohongshu\.com/discovery/item/([a-f0-9]+)"]:
        m = re.search(p, text)
        if m:
            return m.group(1)

    # 2. 短链接：提取完整 URL 传给 API 服务解析
    #    抖音短链接需要 JS 渲染才能重定向，我们直接把 URL 传给第三方 API
    short_link_match = re.search(r"(https?://v\.(?:douyin|xiaohongshu)\.com/\w+)", text)
    if short_link_match:
        return short_link_match.group(1)  # 返回完整短链接，让 API 服务去解析

    # 3. 纯 ID 匹配
    if re.fullmatch(r"[a-f0-9]{10,30}", text):
        return text
    if re.fullmatch(r"\d{10,30}", text):
        return text

    return ""


def _parse_response(data: dict, platform: str, content_id: str, count: int) -> pd.DataFrame:
    """智能解析 API 返回数据"""
    items = _find_comments_list(data)

    if not items:
        raise ValueError(
            f"API 返回了数据，但无法识别评论列表。\n"
            f"返回结构: {list(data.keys()) if isinstance(data, dict) else type(data).__name__}\n"
            f"提示：请检查 API 文档，确认返回格式包含评论数组。"
        )

    items = items[:count]
    comments = []

    for i, item in enumerate(items):
        if not isinstance(item, dict):
            continue

        content = (
            item.get("content") or item.get("text")
            or item.get("comment") or item.get("message")
            or item.get("review") or ""
        )
        if not str(content).strip():
            continue

        username = (
            item.get("username") or item.get("nickname")
            or item.get("user_name") or item.get("author")
            or _extract_nested(item, ["user", "nickname"])
            or _extract_nested(item, ["author", "name"])
            or "匿名用户"
        )

        likes = (
            item.get("likes") or item.get("like_count")
            or item.get("digg_count") or item.get("likeCount")
            or item.get("thumb_up") or 0
        )

        timestamp = _format_timestamp(
            item.get("timestamp") or item.get("create_time")
            or item.get("created_at") or item.get("time")
            or item.get("date") or ""
        )

        comments.append({
            "comment_id": i + 1,
            "username": str(username),
            "content": str(content).strip(),
            "likes": int(likes) if str(likes).isdigit() else 0,
            "timestamp": str(timestamp),
            "platform": platform,
        })

    if not comments:
        raise ValueError("API 返回了评论列表，但所有评论内容为空")

    df = pd.DataFrame(comments)
    df["comment_id"] = range(1, len(df) + 1)
    return df


def _find_comments_list(data, depth: int = 0) -> list:
    """递归查找评论数组"""
    if depth > 5:
        return []

    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
        if any(k in data[0] for k in ("content", "text", "comment", "message")):
            return data

    if isinstance(data, dict):
        for key in ("data", "comments", "items", "list", "results", "reviews",
                     "comment_list", "commentList", "response"):
            if key in data:
                result = _find_comments_list(data[key], depth + 1)
                if result:
                    return result

    return []


def _extract_nested(item: dict, keys: list) -> str:
    """提取嵌套字段值"""
    current = item
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return ""
    return str(current) if current else ""
