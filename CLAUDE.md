# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI 手机系统 — an AI-powered content aggregation server. Users type natural language requests, the system uses **DeepSeek** to understand intent, queries multiple Chinese internet platforms (RSS feeds and public APIs), and renders results as mobile-style cards.

## Architecture

```
ai-server/
├── main.py                 # FastAPI entry: routes, caching layer, aggregator dispatch
├── ai_engine.py            # DeepSeek API: intent analysis + card formatting
├── aggregators/
│   ├── news.py             # 6 RSS sources (知乎/微博/36氪/V2EX/豆瓣/GitHub)
│   ├── music.py            # 网易云音乐 search API
│   ├── video.py            # B站 search + popular API
│   └── social.py           # 微博热搜 + 知乎热榜 APIs
├── static/
│   └── index.html          # SPA frontend (dark theme, mobile-first)
├── requirements.txt
└── .env                    # DEEPSEEK_API_KEY required
```

### Data Flow

```
User Input → DeepSeek analyze_intent()
  → category + keywords
    → AGGREGATORS[category].search(keyword)    # parallel per keyword
      → raw results list
        → DeepSeek format_cards()
          → card JSON array
            → frontend renders cards
```

### Card Types (frontend renders 5 types)
- `music_card` — song name, artist, cover, play button
- `news_card` — title, source badge, summary
- `video_card` — title, author, play count, 2-column grid
- `social_card` — ranked list with hot scores (微博/知乎)
- `text` — generic AI text reply

### Caching Strategy
- **In-memory dict** in `main.py`: caches aggregated results per `category:keywords` key, TTL = 5 min
- **Per-aggregator cache**: each aggregator caches its raw API responses (5-10 min TTL) to avoid redundant network calls
- Cache hit returns `{"source": "cache"}`, miss returns `{"source": "live"}`

## Commands

```bash
# Start server (dev mode with auto-reload)
cd ai-server && python main.py
# Server runs at http://localhost:8000

# Configure API key first
# Edit ai-server/.env: set DEEPSEEK_API_KEY=<your-key>
```

## Key Dependencies
- **fastapi + uvicorn** — HTTP server
- **openai** — DeepSeek API client (OpenAI-compatible)
- **httpx** — async HTTP for aggregator API calls
- **feedparser** — RSS parsing for news aggregator
- **python-dotenv** — .env loading

## Notes
- DeepSeek API is called twice per request: once for intent analysis, once for card formatting
- RSS sources use `rsshub.app` instances (may be unstable; fallbacks in `FALLBACK_RSS`)
- All aggregator API calls are async via `httpx.AsyncClient`
- The frontend is a single HTML file with vanilla JS (no framework)
