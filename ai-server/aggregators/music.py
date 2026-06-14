"""
音乐聚合器 - 通过网页接口搜索音乐
目前支持：网易云音乐搜索
"""

import hashlib
import time
import json


class MusicAggregator:
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 600  # 10分钟缓存（音乐搜索结果相对稳定）

    async def search(self, keyword: str) -> list:
        """
        搜索音乐，返回统一格式的结果列表

        搜索来源：
        - 网易云音乐（主要）
        """
        cache_key = f"music:{keyword}"

        # 检查缓存
        if cache_key in self.cache:
            entry = self.cache[cache_key]
            if time.time() < entry["expires"]:
                return entry["data"]

        results = []

        # 网易云音乐搜索
        netease_results = await self._search_netease(keyword)
        results.extend(netease_results)

        # 写入缓存
        self.cache[cache_key] = {
            "data": results,
            "expires": time.time() + self.cache_ttl,
        }

        return results[:20]

    async def _search_netease(self, keyword: str) -> list:
        """
        通过网易云音乐搜索接口搜索歌曲
        使用公开的搜索 API
        """
        try:
            import httpx

            # 网易云音乐搜索 API
            url = "https://music.163.com/api/search/get"
            params = {
                "s": keyword,
                "type": 1,      # 1=歌曲
                "offset": 0,
                "limit": 10,
            }

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://music.163.com/",
            }

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url, params=params, headers=headers)
                data = response.json()

                items = []
                if data.get("code") == 200:
                    songs = data.get("result", {}).get("songs", [])
                    for song in songs[:10]:
                        # 构建播放地址
                        song_id = song.get("id")
                        artists = ", ".join([a.get("name", "") for a in song.get("artists", [])])

                        items.append({
                            "source": "netease",
                            "title": song.get("name", "未知歌曲"),
                            "description": artists,
                            "url": f"https://music.163.com/song/{song_id}",
                            "thumbnail": "",  # 封面图可以通过 song_id 获取
                            "extra": {
                                "song_id": song_id,
                                "artist": artists,
                                "album": song.get("album", {}).get("name", ""),
                                "duration": song.get("duration", 0),
                                "play_url": f"https://music.163.com/song/media/outer/url?id={song_id}.mp3",
                            }
                        })

                    return items
                else:
                    print(f"网易云 API 返回错误: {data.get('code')}")
                    return []

        except Exception as e:
            print(f"网易云搜索失败: {e}")
            return []

    def _get_netease_play_url(self, song_id: int) -> str:
        """获取网易云音乐播放地址"""
        return f"https://music.163.com/song/media/outer/url?id={song_id}.mp3"
