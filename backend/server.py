from pathlib import Path
import traceback

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.chunking import chunk_text
from backend.embeddings import EmbeddingStore
from backend.rag_chain import RAGChain
from backend.youtube_loader import load_transcript

app = FastAPI(title="YouTube Channel RAG")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = EmbeddingStore()
rag = RAGChain()

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def serve_ui():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health_check():
    return {"status": "ok"}


class IngestRequest(BaseModel):
    url: str = ""
    transcript: str | None = None


class AskRequest(BaseModel):
    question: str
    history: list[dict] = []


@app.post("/ingest")
def ingest_video(req: IngestRequest):
    try:
        url = (req.url or "").strip()
        manual_text = (req.transcript or "").strip()

        if manual_text:
            text = manual_text
            source_label = url or "manual_transcript"
        else:
            if not url:
                raise HTTPException(status_code=400, detail="YouTube URL ya transcript paste karein.")
            text = load_transcript(url)
            source_label = url

        chunks = chunk_text(text)
        if not chunks:
            raise HTTPException(status_code=400, detail="Transcript empty hai.")

        store.add_chunks(chunks, source_label)
        return {"status": "ok", "chunks_added": len(chunks)}
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ask")
def ask_question(req: AskRequest):
    try:
        contexts = store.query(req.question)
        answer = rag.answer(req.question, contexts)
        return {"answer": answer, "contexts": contexts}
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))