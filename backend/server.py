from fastapi import HTTPException
from backend.youtube_loader import load_transcript


@app.post("/ingest")
def ingest_video(payload: IngestRequest):
    manual_text = (payload.manual_transcript or "").strip()

    if manual_text:
        transcript = manual_text
        source = "manual"
    else:
        try:
            transcript = load_transcript(payload.url)
            source = "auto"
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Transcript fetch failed: {exc}",
            ) from exc