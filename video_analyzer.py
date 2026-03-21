"""
video_analyzer.py

Downloads a video from Telegram, extracts evenly-spaced frames,
and sends them to Groq (LLaMA 3.2 Vision) to understand what the
video is about. Returns a structured description + search keywords.

Groq free tier: https://console.groq.com
Model used: llama-3.2-11b-vision-preview (free)
"""

import os
import base64
import tempfile
import json
import re
import logging
import cv2
from groq import Groq

logger = logging.getLogger(__name__)

FRAMES_TO_EXTRACT = int(os.getenv("FRAMES_TO_EXTRACT", "3"))  # Groq supports multiple images per request
GROQ_MODEL = os.getenv("GROQ_VISION_MODEL", "llama-3.2-11b-vision-preview")


def _extract_frames(video_path: str, num_frames: int) -> list[str]:
    """
    Extract `num_frames` evenly-spaced frames from the video.
    Returns a list of base64-encoded JPEG strings.
    """
    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames == 0:
        cap.release()
        raise ValueError("Could not read any frames from the video.")

    # Pick evenly-spaced indices across the whole video
    if num_frames == 1 or total_frames == 1:
        indices = [total_frames // 2]  # middle frame only
    else:
        step = total_frames / num_frames
        indices = [int(step * i + step / 2) for i in range(num_frames)]
        indices = [min(idx, total_frames - 1) for idx in indices]

    frames_b64 = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            continue
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        frames_b64.append(base64.standard_b64encode(buffer).decode("utf-8"))

    cap.release()
    return frames_b64


def analyze_video(video_bytes: bytes) -> dict:
    """
    Analyze video bytes using Groq LLaMA Vision (free tier).

    Returns:
        {
            "description": str,       # human-readable summary of the video
            "keywords": list[str],    # 5-10 search keywords
            "category": str,          # e.g. "cooking", "gaming", "travel"
            "search_query": str,      # ready-to-use YouTube search string
        }
    """
    client = Groq(api_key=os.environ["GROQ_API_KEY"])

    # Write bytes to a temp file so OpenCV can read it
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp.write(video_bytes)
        tmp_path = tmp.name

    try:
        frames_b64 = _extract_frames(tmp_path, FRAMES_TO_EXTRACT)
    finally:
        os.unlink(tmp_path)

    if not frames_b64:
        raise ValueError("No frames could be extracted from the video.")

    # Build message content: interleave frame images with labels
    content = []
    for i, frame_b64 in enumerate(frames_b64):
        content.append({
            "type": "text",
            "text": f"Frame {i + 1} of {len(frames_b64)}:"
        })
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/jpeg;base64,{frame_b64}",
            },
        })

    content.append({
        "type": "text",
        "text": (
            "These are evenly-spaced frames sampled from a video.\n\n"
            "Analyze the frames carefully and respond with ONLY a raw JSON object "
            "(no markdown, no code fences, no extra text) with exactly these fields:\n"
            "{\n"
            '  "description": "<2-3 sentence summary of what the video is about>",\n'
            '  "keywords": ["<keyword1>", "<keyword2>", ...],\n'
            '  "category": "<single word or short phrase, e.g. cooking, gaming, travel, music, sports, tech>",\n'
            '  "search_query": "<the best YouTube search query to find more videos like this>"\n'
            "}\n\n"
            "Be specific. Instead of 'sports', say 'NBA basketball dunks'. "
            "Instead of 'food', say 'Korean street food mukbang'. "
            "Output ONLY the JSON object."
        ),
    })

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": content}],
        max_tokens=512,
        temperature=0.3,
    )

    raw = response.choices[0].message.content.strip()
    logger.debug("Groq raw response: %s", raw)

    # Parse JSON — strip markdown fences if present
    raw_clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
    try:
        result = json.loads(raw_clean)
    except json.JSONDecodeError:
        # Last resort: grab first {...} block
        match = re.search(r"\{.*\}", raw_clean, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            raise ValueError(f"Model did not return valid JSON.\nRaw response:\n{raw}")

    return result
