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


class IngestRequest(BaseModel):
    url: str


class AskRequest(BaseModel):
    question: str
    history: list[dict] = []


@app.post("/ingest")
def ingest_video(req: IngestRequest):
    try:
        text = load_transcript(req.url)
        chunks = chunk_text(text)
        store.add_chunks(chunks, req.url)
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