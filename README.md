# Telegram Video Search Bot

Send any video to this bot and it will:
1. **Analyze** the video using Claude AI (vision) — it extracts frames and understands what the video is about
2. **Search** YouTube for similar videos using the YouTube Data API
3. **Reply** with a list of similar videos with clickable links

## How It Works

```
User sends video → Download → Extract frames → Claude vision analysis
→ YouTube search with AI-generated keywords → Send results back
```

## Requirements

- Python 3.11+
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- An [Anthropic API Key](https://console.anthropic.com) (Claude)
- A [YouTube Data API v3 Key](https://console.cloud.google.com)

## Setup

### 1. Clone and install dependencies

```bash
git clone <repo-url>
cd telegram-video-bot
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your keys:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
ANTHROPIC_API_KEY=your_anthropic_api_key
YOUTUBE_API_KEY=your_youtube_api_key
MAX_RESULTS=5          # number of YouTube results to return
FRAMES_TO_EXTRACT=6    # number of frames extracted per video for analysis
```

### 3. Get your API keys

**Telegram Bot Token:**
1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot`, follow the prompts
3. Copy the token it gives you

**Anthropic API Key:**
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Create an account and go to API Keys
3. Create a new key

**YouTube Data API v3:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable "YouTube Data API v3"
4. Go to Credentials → Create API Key

### 4. Run the bot

```bash
python bot.py
```

## File Structure

```
telegram-video-bot/
├── bot.py              # Main Telegram bot — handles messages & commands
├── video_analyzer.py   # Downloads video, extracts frames, calls Claude vision
├── video_search.py     # Queries YouTube Data API for similar videos
├── requirements.txt    # Python dependencies
├── .env.example        # Example environment variables
└── README.md
```

## Limitations

- Max video size: **50 MB** (Telegram Bot API limit)
- Analysis quality depends on how visually distinct the video frames are
- YouTube API has a daily free quota of 10,000 units (each search costs 100 units → 100 searches/day free)

## Alternative AI Options for Video Analysis

If you don't want to use Claude (Anthropic), here are free/cheaper alternatives:

| Service | Free Tier | Notes |
|---|---|---|
| **Google Gemini** (`google-generativeai`) | Yes — Gemini 1.5 Flash is free | Can analyze video natively (not just frames) |
| **OpenAI GPT-4o** | Pay-per-use | Supports image frames like Claude |
| **Hugging Face** (BLIP / LLaVA) | Free (self-hosted) | Requires more setup, runs locally |
| **Ollama + LLaVA** | Free (local) | Fully offline, no API costs |

To swap to **Google Gemini** (free tier), replace `video_analyzer.py` with the `google-generativeai` SDK — Gemini can accept video files directly without needing frame extraction.
