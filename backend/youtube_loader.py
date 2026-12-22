import re
from youtube_transcript_api import YouTubeTranscriptApi


def extract_video_id(url: str) -> str:
    patterns = [
        r"(?:v=|/)([0-9A-Za-z_-]{11}).*",
        r"youtu\.be/([0-9A-Za-z_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError("Invalid YouTube URL")


def load_transcript(url: str) -> str:
    video_id = extract_video_id(url)
    ytt_api = YouTubeTranscriptApi()

    try:
        fetched = ytt_api.fetch(video_id, languages=["en", "hi"])
    except Exception:
        fetched = ytt_api.fetch(video_id)

    raw_items = fetched.to_raw_data() if hasattr(fetched, "to_raw_data") else fetched
    return " ".join(
        item["text"] if isinstance(item, dict) else item.text
        for item in raw_items
    )