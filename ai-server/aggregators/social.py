"""
社交聚合器 - 聚合社交平台的热门内容
目前支持：微博热搜、知乎热榜
"""

import time


class SocialAggregator:
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 300  # 5分钟缓存（热搜变化快）

    async def search(self, keyword: str) -> list:
        """
        搜索社交内容，返回统一格式的结果列表
        """
        cache_key = f"social:{keyword}"

        # 检查缓存
        if cache_key in self.cache:
            entry = self.cache[cache_key]
            if time.time() < entry["expires"]:
                return entry["data"]

        results = []

        # 获取微博热搜
        weibo_results = await self._get_weibo_hot()
        results.extend(weibo_results)

        # 获取知乎热榜
        zhihu_results = await self._get_zhihu_hot()
        results.extend(zhihu_results)

        # 如果有具体关键词，过滤
        if keyword not in ["", "社交", "热点", "热搜", "热门"]:
            keyword_lower = keyword.lower()
            results = [r for r in results if keyword_lower in r["title"].lower()]

        # 写入缓存
        self.cache[cache_key] = {
            "data": results,
            "expires": time.time() + self.cache_ttl,
        }

        return results[:20]

    async def _get_weibo_hot(self) -> list:
        """获取微博热搜榜"""
        try:
            import httpx

            # 微博热搜 API（通过第三方接口）
            url = "https://weibo.com/ajax/side/hotSearch"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://weibo.com/",
            }

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, headers=headers)
                data = response.json()

                items = []
                hot_scheme = data.get("data", {}).get("hot_scheme", {})
                realtime = hot_scheme.get("list", [])

                # 也可以从 realtime 获取
                realtime_list = data.get("data", {}).get("realtime", [])

                for item in realtime_list[:15]:
                    word = item.get("word", "")
                    rank = item.get("rank", 0)
                    hot_num = item.get("num", 0)

                    if word:
                        items.append({
                            "source": "weibo",
                            "title": word,
                            "description": f"热度: {self._format_hot(hot_num)}" if hot_num else "微博热搜",
                            "url": f"https://s.weibo.com/weibo?q={word}",
                            "thumbnail": "",
                            "extra": {
                                "rank": rank,
                                "hot": hot_num,
                            }
                        })

                return items

        except Exception as e:
            print(f"微博热搜获取失败: {e}")
            return []

    async def _get_zhihu_hot(self) -> list:
        """获取知乎热榜"""
        try:
            import httpx

            # 知乎热榜 API
            url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total"
            params = {"limit": 10}
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://www.zhihu.com/",
            }

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, params=params, headers=headers)
                data = response.json()

                items = []
                for item in data.get("data", [])[:10]:
                    target = item.get("target", {})
                    title = target.get("title", "")

                    # 热度指标
                    metrics = {
                        "热度": item.get("detail_text", ""),
                    }

                    if title:
                        items.append({
                            "source": "zhihu",
                            "title": title,
                            "description": f"知乎热榜 · {item.get('detail_text', '')}",
                            "url": target.get("url", ""),
                            "thumbnail": "",
                            "extra": metrics,
                        })

                return items

        except Exception as e:
            print(f"知乎热榜获取失败: {e}")
            return []

    def _format_hot(self, num: int) -> str:
        """格式化热度数字"""
        if num >= 1000000:
            return f"{num/10000:.0f}万"
        elif num >= 10000:
            return f"{num/10000:.1f}万"
        return str(num)
