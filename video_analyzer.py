"""
video_analyzer.py

Downloads a video from Telegram, extracts evenly-spaced frames,
and sends them to Claude vision to understand what the video is about.
Returns a structured description + search keywords.
"""

import os
import base64
import tempfile
import logging
import cv2
import anthropic

logger = logging.getLogger(__name__)

FRAMES_TO_EXTRACT = int(os.getenv("FRAMES_TO_EXTRACT", "6"))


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

    # Pick evenly-spaced indices, always including first and last
    indices = set()
    indices.add(0)
    indices.add(total_frames - 1)
    step = max(1, total_frames // (num_frames - 1))
    for i in range(0, total_frames, step):
        indices.add(i)
    indices = sorted(indices)[:num_frames]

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
    Analyze video bytes using Claude vision.

    Returns:
        {
            "description": str,       # human-readable summary of the video
            "keywords": list[str],    # 5-10 search keywords
            "category": str,          # e.g. "cooking", "gaming", "travel"
            "search_query": str,      # ready-to-use YouTube search string
        }
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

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

    # Build the message content: one image block per frame + instruction
    content = []
    for i, frame_b64 in enumerate(frames_b64):
        content.append({
            "type": "text",
            "text": f"Frame {i + 1} of {len(frames_b64)}:"
        })
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": frame_b64,
            },
        })

    content.append({
        "type": "text",
        "text": (
            "These are evenly-spaced frames from a video the user sent me.\n\n"
            "Please analyze them carefully and respond with a JSON object (no markdown fences) "
            "containing exactly these fields:\n"
            "{\n"
            '  "description": "<2-3 sentence summary of what the video is about>",\n'
            '  "keywords": ["<keyword1>", "<keyword2>", ...],  // 5 to 10 specific keywords\n'
            '  "category": "<single word or short phrase, e.g. cooking, gaming, travel, music, sports>",\n'
            '  "search_query": "<best YouTube search query to find similar videos>"\n'
            "}\n\n"
            "Be as specific as possible. For example, instead of 'sports', say 'NBA basketball highlights'."
        ),
    })

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        messages=[{"role": "user", "content": content}],
    )

    raw = response.content[0].text.strip()

    # Parse JSON - Claude should return clean JSON per the prompt
    import json
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: extract JSON block if Claude wrapped it anyway
        import re
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            raise ValueError(f"Claude did not return valid JSON. Raw response:\n{raw}")

    return result
