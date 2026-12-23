import os
import re
import requests
from youtube_transcript_api import YouTubeTranscriptApi


def extract_video_id(url: str) -> str:
    match = re.search(r"(?:v=|\/|youtu\.be\/)([0-9A-Za-z_-]{11})", url or "")
    if not match:
        raise ValueError("Invalid YouTube URL.")
    return match.group(1)


def _extract_supadata_text(payload: dict) -> str:
    content = payload.get("content")
    if isinstance(content, str) and content.strip():
        return content.strip()

    if isinstance(content, list):
        parts = [
            seg.get("text", "") if isinstance(seg, dict) else str(seg)
            for seg in content
        ]
        joined = " ".join(p.strip() for p in parts if p and p.strip()).strip()
        if joined:
            return joined

    transcript = payload.get("transcript")
    if isinstance(transcript, str) and transcript.strip():
        return transcript.strip()

    return ""


def load_transcript(url: str) -> str:
    api_key = os.getenv("SUPADATA_API_KEY", "").strip()
    video_id = extract_video_id(url)

    # 1. Cloud / Render path: Supadata API (do NOT fall back to 403 local fetch when key is set)
    if api_key:
        resp = requests.get(
            "https://api.supadata.ai/v1/transcript",
            params={"url": url, "text": "true"},
            headers={"x-api-key": api_key},
            timeout=30,
        )

        if resp.status_code == 200:
            data = resp.json() if resp.content else {}
            text = _extract_supadata_text(data)
            if text:
                return text
            raise RuntimeError(f"Supadata returned empty transcript for {video_id}.")

        raise RuntimeError(
            f"Supadata API failed (status={resp.status_code}): {resp.text[:300]}"
        )

    # 2. Local fallback (only when SUPADATA_API_KEY is not set)
    ytt_api = YouTubeTranscriptApi()
    fetched = ytt_api.fetch(video_id)
    parts = [
        snippet.text if hasattr(snippet, "text") else snippet["text"]
        for snippet in fetched
    ]
    text = " ".join(p.strip() for p in parts if p and p.strip()).strip()
    if not text:
        raise RuntimeError(f"Local transcript fetch returned empty for {video_id}.")
    return text