"""
bot.py

Entry point for the Telegram Video Search Bot.

Flow:
  1. User sends a video (or video file) to the bot.
  2. Bot downloads the video.
  3. video_analyzer.py extracts frames and asks Claude what the video is about.
  4. video_search.py queries YouTube for similar videos.
  5. Bot replies with a formatted list of results.
"""

import os
import logging
from dotenv import load_dotenv

load_dotenv()

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from video_analyzer import analyze_video
from video_search import search_youtube

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Max video size to download (50 MB)
MAX_VIDEO_BYTES = 50 * 1024 * 1024


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hi! Send me any video and I'll analyze it, then find similar videos on YouTube for you.\n\n"
        "Supported formats: MP4, MOV, AVI, MKV (max 50 MB)."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Just send me a video directly in the chat.\n"
        "I will:\n"
        "  1. Analyze what the video is about using AI\n"
        "  2. Search YouTube for similar videos\n"
        "  3. Send you the top results with links\n\n"
        "Commands:\n"
        "  /start  - Welcome message\n"
        "  /help   - This message"
    )


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle both Telegram 'video' and 'document' (video file) messages."""
    message = update.message

    # Determine which file object we received
    if message.video:
        file_obj = message.video
        file_size = file_obj.file_size or 0
    elif message.document and message.document.mime_type and message.document.mime_type.startswith("video/"):
        file_obj = message.document
        file_size = file_obj.file_size or 0
    else:
        await message.reply_text("Please send a video file.")
        return

    if file_size > MAX_VIDEO_BYTES:
        await message.reply_text(
            f"Sorry, the video is too large ({file_size // (1024*1024)} MB). "
            "Please send a video under 50 MB."
        )
        return

    # Acknowledge receipt
    status_msg = await message.reply_text("Got your video! Analyzing it now... This may take a moment.")

    try:
        # 1. Download video
        tg_file = await context.bot.get_file(file_obj.file_id)
        video_bytes = await tg_file.download_as_bytearray()

        await status_msg.edit_text("Video downloaded. Extracting content with AI...")

        # 2. Analyze with Claude
        analysis = analyze_video(bytes(video_bytes))
        description = analysis.get("description", "")
        keywords = analysis.get("keywords", [])
        category = analysis.get("category", "")
        search_query = analysis.get("search_query", " ".join(keywords[:5]))

        logger.info("Analysis complete. Category: %s | Query: %s", category, search_query)

        await status_msg.edit_text(f"Analysis done! Searching YouTube for similar videos...")

        # 3. Search YouTube
        results = search_youtube(search_query, keywords)

        # 4. Format and send response
        if not results:
            await status_msg.edit_text(
                f"I analyzed your video:\n\n{description}\n\n"
                "Unfortunately I couldn't find similar videos on YouTube right now. "
                "Try again in a moment!"
            )
            return

        lines = [
            f"Here's what I found in your video:\n",
            f"*Category:* {category}",
            f"*Summary:* {description}\n",
            f"*Similar videos on YouTube:*",
        ]
        for i, r in enumerate(results, 1):
            lines.append(
                f"{i}. [{r['title']}]({r['url']})\n"
                f"   _{r['channel']}_"
            )

        reply_text = "\n".join(lines)

        await status_msg.edit_text(
            reply_text,
            parse_mode="Markdown",
            disable_web_page_preview=False,
        )

    except Exception as e:
        logger.exception("Error processing video")
        await status_msg.edit_text(
            "Sorry, something went wrong while processing your video. "
            f"Error: {e}\n\nPlease try again."
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set in the environment.")

    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))

    logger.info("Bot is running...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
