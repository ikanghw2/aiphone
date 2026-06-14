"""
AI 聚合服务器 - 主入口
用户输入 → DeepSeek 理解意图 → 聚合服务搜索 → DeepSeek 格式化卡片 → 返回前端
"""

import os
import json
import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from ai_engine import AIEngine
from aggregators.news import NewsAggregator
from aggregators.music import MusicAggregator
from aggregators.video import VideoAggregator
from aggregators.social import SocialAggregator

# 加载 .env 配置
load_dotenv()

app = FastAPI(title="AI 手机系统 - 聚合服务器")

# 挂载静态文件（前端页面）
app.mount("/static", StaticFiles(directory="static"), name="static")

# 初始化各模块
ai_engine = AIEngine()
news_agg = NewsAggregator()
music_agg = MusicAggregator()
video_agg = VideoAggregator()
social_agg = SocialAggregator()

# 注册所有聚合器
AGGREGATORS = {
    "news": news_agg,
    "music": music_agg,
    "video": video_agg,
    "social": social_agg,
}

# 简单内存缓存
CACHE = {}
CACHE_TTL = 300  # 缓存有效期5分钟


class ChatRequest(BaseModel):
    message: str


def get_cache_key(category: str, keywords: list) -> str:
    """生成缓存键"""
    return f"{category}:{','.join(sorted(keywords))}"


def get_from_cache(key: str):
    """从缓存获取"""
    if key in CACHE:
        entry = CACHE[key]
        if time.time() < entry["expires"]:
            return entry["data"]
        else:
            del CACHE[key]
    return None


def set_cache(key: str, data):
    """写入缓存"""
    CACHE[key] = {
        "data": data,
        "expires": time.time() + CACHE_TTL,
    }


@app.get("/")
async def root():
    """返回前端页面"""
    with open("static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    核心 API：接收用户输入，返回 AI 卡片

    流程：
    1. DeepSeek 理解用户意图
    2. 根据意图调对应聚合器搜索
    3. DeepSeek 格式化结果为卡片
    4. 返回卡片 JSON
    """
    user_input = request.message.strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="请输入内容")

    try:
        # 第1步：DeepSeek 理解意图
        intent = ai_engine.analyze_intent(user_input)
        category = intent.get("category", "other")
        keywords = intent.get("keywords", [user_input])

        # 第2步：检查缓存
        cache_key = get_cache_key(category, keywords)
        cached = get_from_cache(cache_key)
        if cached:
            return JSONResponse({
                "cards": cached,
                "source": "cache"
            })

        # 第3步：调对应聚合器搜索
        all_results = []
        if category in AGGREGATORS:
            for keyword in keywords:
                results = await AGGREGATORS[category].search(keyword)
                all_results.extend(results)
        else:
            # 对于"other"类别或没有对应聚合器的，直接返回 AI 回复
            return JSONResponse({
                "cards": [{
                    "type": "text",
                    "title": "AI 回复",
                    "content": intent.get("reply", "好的，我记下了。")
                }],
                "source": "ai"
            })

        # 第4步：DeepSeek 格式化为卡片
        cards = ai_engine.format_cards(category, all_results, user_input)

        # 第5步：写入缓存（仅对有结果的内容）
        if cards and cards[0].get("type") != "text":
            set_cache(cache_key, cards)

        return JSONResponse({
            "cards": cards,
            "source": "live"
        })

    except Exception as e:
        # 出错时返回友好的错误卡片
        return JSONResponse({
            "cards": [{
                "type": "text",
                "title": "😅 出错了",
                "content": f"处理请求时遇到问题：{str(e)}\n\n请稍后再试。"
            }],
            "source": "error"
        })


@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok", "time": time.time()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("SERVER_HOST", "0.0.0.0"),
        port=int(os.getenv("SERVER_PORT", 8000)),
        reload=True
    )
