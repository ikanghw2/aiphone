# AI 聚合服务器 — 已完成

## 项目结构

```
ai-server/
├── main.py                 # FastAPI 服务器主入口（API路由 + 缓存 + 聚合调度）
├── ai_engine.py            # AI引擎（调用DeepSeek API，意图分析 + 卡片格式化）
├── aggregators/
│   ├── __init__.py
│   ├── news.py             # 资讯聚合（RSS多源：知乎/微博/36氪/V2EX/豆瓣/GitHub）
│   ├── music.py            # 音乐聚合（网易云音乐搜索）
│   ├── video.py            # 视频聚合（B站搜索 + B站热门）
│   └── social.py           # 社交聚合（微博热搜 + 知乎热榜）
├── static/
│   └── index.html          # 前端卡片页面（深色主题，手机风格）
├── requirements.txt        # Python依赖
└── .env                    # DeepSeek API密钥配置
```

## 核心功能

| 功能 | 说明 |
|------|------|
| **AI意图理解** | 用户输入 → DeepSeek分析 → 返回类别+关键词 |
| **资讯聚合** | 6个RSS源同时搜索，去重后返回 |
| **音乐聚合** | 网易云音乐搜索（歌曲名+歌手+播放链接） |
| **视频聚合** | B站搜索（标题+UP主+播放量） |
| **社交聚合** | 微博热搜+知乎热榜 |
| **卡片渲染** | 4种卡片（音乐/新闻/视频/社交）+ AI文本回复 |
| **缓存机制** | 热门内容缓存5-10分钟，<3秒响应 |
| **前端界面** | 手机风格、深色主题、卡片动画 |

## 启动方式

```bash
cd ai-server

# 1. 先配置API密钥
# 编辑 .env 文件，填入你的 DeepSeek API Key

# 2. 启动服务器
python main.py

# 3. 打开浏览器
# http://localhost:8000
```

## 测试过的API

- ✅ `GET /api/health` — 健康检查
- ✅ `GET /` — 前端卡片页面（200 OK）
- ⚠️ `POST /api/chat` — 需要配置 DeepSeek API Key 后生效

## 下一步

1. 注册 DeepSeek → 获取 API Key → 填入 .env
2. 启动服务器 → 浏览器中测试各功能
3. 加更多聚合源（抖音、小红书、Spotify等）
4. 加流式响应（WebSocket）
