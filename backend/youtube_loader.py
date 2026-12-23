import os
import re
import requests
from youtube_transcript_api import YouTubeTranscriptApi


def extract_video_id(url: str) -> str:
  match = re.search(r"(?:v=|\/|youtu\.be\/)([0-9A-Za-z_-]{11})", url)
  if not match:
    raise ValueError("Invalid YouTube URL.")
  return match.group(1)


def load_transcript(url: str) -> str:
  api_key = os.getenv("SUPADATA_API_KEY", "").strip()

  # 1. Supadata API (bypasses Render cloud IP blocks)
  if api_key:
    resp = requests.get(
        "https://api.supadata.ai/v1/transcript",
        params={"url": url, "text": "true"},
        headers={"x-api-key": api_key},
        timeout=30,
    )
    if resp.status_code == 200:
      data = resp.json()
      content = data.get("content", "")
      if isinstance(content, list):
        text = " ".join(seg.get("text", "") for seg in content).strip()
      else:
        text = str(content).strip()
      if text:
        return text
      raise RuntimeError("Supadata returned an empty transcript.")
    raise RuntimeError(
        f"Supadata API failed ({resp.status_code}): {resp.text}"
    )

  # 2. Local fallback (works on home/laptop IP)
  video_id = extract_video_id(url)
  transcript = YouTubeTranscriptApi.get_transcript(video_id)
  return " ".join(item["text"] for item in transcript) 