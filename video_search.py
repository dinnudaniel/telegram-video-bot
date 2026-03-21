"""
video_search.py

Uses the YouTube Data API v3 to search for videos similar to
what was analyzed. Returns a list of result dicts.
"""

import os
import logging
from googleapiclient.discovery import build

logger = logging.getLogger(__name__)

MAX_RESULTS = int(os.getenv("MAX_RESULTS", "5"))


def search_youtube(search_query: str, keywords: list[str], max_results: int = MAX_RESULTS) -> list[dict]:
    """
    Search YouTube for videos matching `search_query`.
    Falls back to joining keywords if the primary query returns nothing.

    Returns list of:
        {
            "title": str,
            "url": str,
            "channel": str,
            "description": str,
        }
    """
    youtube = build("youtube", "v3", developerKey=os.environ["YOUTUBE_API_KEY"])

    def _do_search(query: str) -> list[dict]:
        response = youtube.search().list(
            q=query,
            part="snippet",
            type="video",
            maxResults=max_results,
            relevanceLanguage="en",
            safeSearch="none",
            videoEmbeddable="true",
        ).execute()

        results = []
        for item in response.get("items", []):
            video_id = item["id"]["videoId"]
            snippet = item["snippet"]
            results.append({
                "title": snippet.get("title", "No title"),
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "channel": snippet.get("channelTitle", "Unknown channel"),
                "description": snippet.get("description", "")[:200],
            })
        return results

    results = _do_search(search_query)

    # Fallback: broader keyword search
    if not results and keywords:
        fallback_query = " ".join(keywords[:5])
        logger.info("Primary search returned nothing, trying fallback: %s", fallback_query)
        results = _do_search(fallback_query)

    return results
