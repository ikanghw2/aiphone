"""
资讯聚合器 - 通过 RSS 聚合多个新闻源
"""

import feedparser
import time


# RSS 源配置
RSS_SOURCES = {
    "知乎热榜": "https://rsshub.app/zhihu/hotlist",
    "微博热搜": "https://rsshub.app/weibo/hot/search",
    "36氪": "https://rsshub.app/36kr/motif/107",
    "V2EX 热门": "https://rsshub.app/v2ex/topics/latest",
    "豆瓣热门": "https://rsshub.app/douban/group/explore",
    "GitHub 热榜": "https://rsshub.app/github/trending/daily",
}

# 备用 RSS 源（如果上面的 RSSHub 不稳定）
FALLBACK_RSS = {
    "Hacker News": "https://hnrss.org/frontpage",
    "Solidot": "https://rsshub.app/solidot/linux",
}


class NewsAggregator:
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 300  # 5分钟缓存

    async def search(self, keyword: str) -> list:
        """
        搜索新闻，返回统一格式的结果列表

        如果有关键词，在所有 RSS 源中搜索标题匹配的文章
        如果没有具体关键词（如"新闻"、"热点"），返回各源热门
        """
        all_items = []

        # 判断是否需要按关键词过滤
        need_filter = keyword not in ["", "新闻", "热点", "资讯", "今天"]

        for source_name, rss_url in RSS_SOURCES.items():
            items = self._fetch_rss(source_name, rss_url)

            if need_filter:
                # 按关键词过滤标题
                keyword_lower = keyword.lower()
                for item in items:
                    if keyword_lower in item["title"].lower():
                        all_items.append(item)
            else:
                # 每个源取前5条热门
                all_items.extend(items[:5])

        # 如果主源没结果，尝试备用源
        if not all_items:
            for source_name, rss_url in FALLBACK_RSS.items():
                items = self._fetch_rss(source_name, rss_url)
                if need_filter:
                    keyword_lower = keyword.lower()
                    for item in items:
                        if keyword_lower in item["title"].lower():
                            all_items.append(item)
                else:
                    all_items.extend(items[:5])

        # 去重（按标题去重）
        seen = set()
        unique_items = []
        for item in all_items:
            title = item["title"]
            if title not in seen:
                seen.add(title)
                unique_items.append(item)

        return unique_items[:20]  # 最多返回20条

    def _fetch_rss(self, source_name: str, rss_url: str) -> list:
        """获取单个 RSS 源的内容"""
        # 检查缓存
        if rss_url in self.cache:
            entry = self.cache[rss_url]
            if time.time() < entry["expires"]:
                return entry["data"]

        try:
            feed = feedparser.parse(rss_url)
            items = []

            for entry in feed.entries[:15]:
                items.append({
                    "source": source_name,
                    "title": entry.get("title", "无标题"),
                    "description": self._clean_html(entry.get("summary", "")),
                    "url": entry.get("link", ""),
                    "thumbnail": "",
                    "extra": {
                        "published": entry.get("published", ""),
                        "author": entry.get("author", ""),
                    }
                })

            # 写入缓存
            self.cache[rss_url] = {
                "data": items,
                "expires": time.time() + self.cache_ttl,
            }

            return items

        except Exception as e:
            print(f"获取 RSS 失败 [{source_name}]: {e}")
            return []

    def _clean_html(self, html_text: str) -> str:
        """简单去除 HTML 标签"""
        import re
        clean = re.sub(r'<[^>]+>', '', html_text)
        clean = clean.replace('\n', ' ').strip()
        # 限制长度
        if len(clean) > 200:
            clean = clean[:200] + "..."
        return clean
