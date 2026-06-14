"""
视频聚合器 - 聚合多个视频平台的热门内容
目前支持：B站热门视频
"""

import time


class VideoAggregator:
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 600  # 10分钟缓存

    async def search(self, keyword: str) -> list:
        """
        搜索视频，返回统一格式的结果列表
        """
        cache_key = f"video:{keyword}"

        # 检查缓存
        if cache_key in self.cache:
            entry = self.cache[cache_key]
            if time.time() < entry["expires"]:
                return entry["data"]

        results = []

        # B站搜索
        bilibili_results = await self._search_bilibili(keyword)
        results.extend(bilibili_results)

        # 写入缓存
        self.cache[cache_key] = {
            "data": results,
            "expires": time.time() + self.cache_ttl,
        }

        return results[:20]

    async def _search_bilibili(self, keyword: str) -> list:
        """
        搜索 B站视频
        使用 B站公开搜索 API
        """
        try:
            import httpx

            # B站搜索 API
            url = "https://api.bilibili.com/x/web-interface/search/type"
            params = {
                "search_type": "video",
                "keyword": keyword,
                "page": 1,
            }

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://www.bilibili.com/",
            }

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, params=params, headers=headers)
                data = response.json()

                items = []
                if data.get("code") == 0:
                    videos = data.get("data", {}).get("result", [])
                    for v in videos[:10]:
                        items.append({
                            "source": "bilibili",
                            "title": v.get("title", "").replace("<em class=\"keyword\">", "").replace("</em>", ""),
                            "description": f"UP主: {v.get('author', '')} | 播放: {self._format_count(v.get('play', 0))}",
                            "url": f"https://www.bilibili.com/video/{v.get('bvid', '')}",
                            "thumbnail": v.get("pic", ""),
                            "extra": {
                                "author": v.get("author", ""),
                                "play_count": v.get("play", 0),
                                "duration": v.get("duration", ""),
                                "bvid": v.get("bvid", ""),
                            }
                        })

                    return items
                else:
                    print(f"B站 API 返回错误: {data.get('code')}")
                    return []

        except Exception as e:
            print(f"B站搜索失败: {e}")
            return []

    async def _get_bilibili_hot(self) -> list:
        """
        获取 B站热门视频（不用关键词时使用）
        """
        try:
            import httpx

            url = "https://api.bilibili.com/x/web-interface/popular"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://www.bilibili.com/",
            }

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, params={"pn": 1, "ps": 10}, headers=headers)
                data = response.json()

                items = []
                if data.get("code") == 0:
                    videos = data.get("data", {}).get("list", [])
                    for v in videos[:10]:
                        items.append({
                            "source": "bilibili",
                            "title": v.get("title", ""),
                            "description": f"UP主: {v.get('owner', {}).get('name', '')} | 播放: {self._format_count(v.get('stat', {}).get('view', 0))}",
                            "url": f"https://www.bilibili.com/video/{v.get('bvid', '')}",
                            "thumbnail": v.get("pic", ""),
                            "extra": {
                                "author": v.get("owner", {}).get("name", ""),
                                "play_count": v.get("stat", {}).get("view", 0),
                                "duration": v.get("duration", ""),
                            }
                        })

                return items

        except Exception as e:
            print(f"B站热门获取失败: {e}")
            return []

    def _format_count(self, count: int) -> str:
        """格式化数字显示"""
        if count >= 10000:
            return f"{count/10000:.1f}万"
        elif count >= 1000:
            return f"{count/1000:.1f}千"
        return str(count)
