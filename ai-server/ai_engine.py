"""
AI 引擎 - 调用 DeepSeek API
负责：理解用户意图 + 将聚合结果格式化为卡片
"""

import os
import json
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class AIEngine:
    def __init__(self):
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key or api_key == "sk-你的key放这里":
            print("⚠️  警告：DEEPSEEK_API_KEY 未设置！请在 .env 文件中配置。")
            print("   注册地址：https://platform.deepseek.com")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com"
        )
        self.model = "deepseek-chat"

    def analyze_intent(self, user_input: str) -> dict:
        """
        分析用户意图，返回类别和关键词

        返回格式：
        {
            "category": "news|music|video|social|communication|other",
            "keywords": ["关键词1", "关键词2"],
            "reply": "如果不是以上类别，AI的直接回复"
        }
        """
        prompt = f"""你是AI手机系统的意图分析引擎。请分析用户的输入，判断他想做什么。

用户输入：{user_input}

请从以下类别中选择一个：
- news: 看新闻、资讯、热点
- music: 听歌、音乐
- video: 看视频、电影、电视剧
- social: 社交、朋友圈、微博
- communication: 打电话、发短信、联系某人
- other: 其他（聊天、问答、闲聊）

返回JSON格式（不要加其他文字）：
{{"category": "类别", "keywords": ["搜索关键词"], "reply": "如果是other类别，给出友好的回复"}}

注意：
1. keywords 是从用户输入中提取的搜索关键词
2. reply 只在 category 为 other 时使用
3. 如果用户想听歌，keywords 应该是歌手名或歌曲名"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一个意图分析引擎，只返回JSON。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,  # 低温度，保持稳定
            max_tokens=200,
        )

        content = response.choices[0].message.content.strip()

        # 提取 JSON（有时AI会加 ``` 标记）
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        # 解析失败时的默认值
        return {"category": "other", "keywords": [user_input], "reply": content}

    def format_cards(self, category: str, results: list, user_input: str) -> list:
        """
        将聚合结果格式化为卡片 JSON

        参数：
        - category: 类别
        - results: 聚合搜索结果列表
        - user_input: 用户原始输入

        返回卡片列表：
        [{"type": "music_card", "title": "...", "items": [...], "actions": [...]}]
        """
        if not results:
            return [{
                "type": "text",
                "title": "没有找到相关结果",
                "content": f"没有找到与「{user_input}」相关的内容，请换个关键词试试。"
            }]

        # 把搜索结果交给DeepSeek格式化
        prompt = f"""你是AI手机系统的卡片格式化引擎。

用户输入：{user_input}
类别：{category}
搜索结果（JSON格式）：
{json.dumps(results, ensure_ascii=False, indent=2)}

请将以上搜索结果格式化为卡片。卡片类型对照：
- news → news_card: 标题、摘要、来源标签
- music → music_card: 歌曲名、歌手、封面图
- video → video_card: 视频标题、UP主、播放量
- social → social_card: 话题、热度、来源

返回JSON数组格式（不要加其他文字）：
[
  {{
    "type": "news_card|music_card|video_card|social_card",
    "title": "卡片标题",
    "items": [
      {{
        "title": "标题",
        "description": "描述",
        "source": "来源",
        "url": "链接",
        "thumbnail": "封面图URL（如果有）"
      }}
    ],
    "actions": ["操作1", "操作2"]
  }}
]

注意：
1. 如果结果太多，每个卡片最多显示10条
2. 可以生成多个卡片（比如分不同来源）
3. actions 是可操作按钮（如"刷新"、"播放"、"查看详情"）"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一个卡片格式化引擎，只返回JSON数组。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000,
        )

        content = response.choices[0].message.content.strip()

        # 提取 JSON
        json_match = re.search(r'\[.*\]', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        # 格式化失败，返回简单文本卡片
        items = []
        for r in results[:10]:
            items.append({
                "title": r.get("title", "未知"),
                "description": r.get("description", ""),
                "source": r.get("source", ""),
                "url": r.get("url", ""),
            })

        return [{
            "type": f"{category}_card",
            "title": f"搜索结果",
            "items": items,
            "actions": ["刷新"]
        }]
