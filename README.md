# Telegram Video Search Bot

Send any video to this bot and it will:
1. **Analyze** the video using Groq LLaMA 3.2 Vision (free) — extracts frames and understands what the video is about
2. **Search** YouTube for similar videos using the YouTube Data API
3. **Reply** with a list of similar videos with clickable links

## How It Works

```
User sends video
      ↓
Download video from Telegram
      ↓
Extract 3 evenly-spaced frames (OpenCV)
      ↓
Send frames to Groq LLaMA 3.2 Vision (FREE)
→ Returns: description, keywords, category, search query
      ↓
Search YouTube with AI-generated query
      ↓
Send top results back to user on Telegram
```

## Why Groq?

- **Free tier** with generous rate limits at [console.groq.com](https://console.groq.com)
- Supports **LLaMA 3.2 Vision** (11B and 90B) — can analyze images/video frames
- Fast inference, reliable API
- No credit card required for free tier

## Requirements

- Python 3.11+
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- A **Groq API Key** — free at [console.groq.com](https://console.groq.com)
- A [YouTube Data API v3 Key](https://console.cloud.google.com) — free (100 searches/day)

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

Edit `.env`:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
GROQ_API_KEY=your_groq_api_key
YOUTUBE_API_KEY=your_youtube_api_key

# Optional
GROQ_VISION_MODEL=llama-3.2-11b-vision-preview
MAX_RESULTS=5
FRAMES_TO_EXTRACT=3
```

### 3. Get your API keys

**Telegram Bot Token:**
1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot` and follow the prompts

**Groq API Key (FREE):**
1. Go to [console.groq.com](https://console.groq.com)
2. Sign up (no credit card needed)
3. Go to API Keys → Create new key

**YouTube Data API v3:**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project → Enable "YouTube Data API v3"
3. Create an API Key under Credentials

### 4. Run the bot

```bash
python bot.py
```

## File Structure

```
telegram-video-bot/
├── bot.py              # Main Telegram bot — handles messages & commands
├── video_analyzer.py   # Extracts frames, calls Groq LLaMA Vision for analysis
├── video_search.py     # Queries YouTube Data API for similar videos
├── requirements.txt    # Python dependencies
├── .env.example        # Example environment variables
└── README.md
```

## Free Tier Limits

| Service | Free Limit |
|---|---|
| **Groq** | 14,400 requests/day, 30 req/min (LLaMA 3.2 Vision) |
| **YouTube Data API** | 10,000 units/day — each search costs 100 units = **100 searches/day free** |
| **Telegram Bot API** | No limit |
