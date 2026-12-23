import os
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.youtube_loader import load_transcript

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="YouTube Channel RAG")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

_STATE_LOCK = threading.Lock()
_RAG_STATE: dict[str, Any] = {
    "url": "",
    "source": "",
    "transcript": "",
    "chunks": [],
    "store": None,
}


def _chunk_transcript(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    try:
        from backend.chunking import chunk_text  # type: ignore

        chunks = chunk_text(text)
        if isinstance(chunks, list) and chunks:
            return [str(c).strip() for c in chunks if str(c).strip()]
    except ImportError:
        pass

    words = text.split()
    if not words:
        return []
    step = max(1, chunk_size - overlap)
    return [
        " ".join(words[i : i + chunk_size])
        for i in range(0, len(words), step)
    ]


def _build_index(chunks: list[str]) -> Any:
    try:
        from backend.embeddings import VectorStore  # type: ignore

        store = VectorStore()
        if hasattr(store, "fit"):
            store.fit(chunks)
            return store
        if hasattr(store, "add_texts"):
            store.add_texts(chunks)
            return store
    except ImportError:
        pass

    from sklearn.feature_extraction.text import TfidfVectorizer

    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(chunks)
    return {"vectorizer": vectorizer, "matrix": matrix, "chunks": chunks}


def _retrieve_context(store: Any, chunks: list[str], question: str, top_k: int = 4) -> list[str]:
    if not chunks:
        return []

    if hasattr(store, "search"):
        results = store.search(question, k=top_k)
        return [str(r) for r in results]
    if hasattr(store, "query"):
        results = store.query(question, top_k=top_k)
        return [str(r) for r in results]

    if isinstance(store, dict) and "vectorizer" in store and "matrix" in store:
        from sklearn.metrics.pairwise import cosine_similarity

        q_vec = store["vectorizer"].transform([question])
        scores = cosine_similarity(q_vec, store["matrix"]).flatten()
        top_indices = scores.argsort()[::-1][:top_k]
        return [chunks[i] for i in top_indices if scores[i] > 0] or chunks[:top_k]

    return chunks[:top_k]


def _generate_answer(question: str, context_chunks: list[str]) -> str:
    try:
        from backend.rag_chain import answer_question  # type: ignore

        return answer_question(question=question, context=context_chunks)
    except ImportError:
        pass

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GROQ_API_KEY is not configured on the server.",
        )

    import requests

    context_text = "\n\n---\n\n".join(context_chunks)
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Answer strictly using the provided video transcript context. "
                        "If the answer is not in the context, say you do not know."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context_text}\n\nQuestion: {question}",
                },
            ],
        },
        timeout=45,
    )
    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Groq API error ({resp.status_code}): {resp.text[:300]}",
        )

    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


class IngestRequest(BaseModel):
    url: str = ""
    manual_transcript: str | None = None


class AskRequest(BaseModel):
    question: str


@app.get("/")
def serve_index() -> Any:
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"status": "ok", "message": "Frontend not found"}


@app.get("/health")
def health() -> dict[str, Any]:
    with _STATE_LOCK:
        chunk_count = len(_RAG_STATE["chunks"])
        active_source = _RAG_STATE["source"] or None
    return {
        "status": "ok",
        "supadata_configured": bool(os.getenv("SUPADATA_API_KEY", "").strip()),
        "groq_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "chunks_indexed": chunk_count,
        "source": active_source,
    }


@app.post("/ingest")
def ingest_video(payload: IngestRequest) -> dict[str, Any]:
    manual_text = (payload.manual_transcript or "").strip()
    url = (payload.url or "").strip()

    if manual_text:
        transcript = manual_text
        source = "manual"
    else:
        if not url:
            raise HTTPException(
                status_code=400,
                detail="Provide a YouTube URL or paste a manual transcript.",
            )
        try:
            transcript = load_transcript(url)
            source = "auto"
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Transcript fetch failed: {exc}",
            ) from exc

    chunks = _chunk_transcript(transcript)
    if not chunks:
        raise HTTPException(status_code=422, detail="Transcript produced no chunks.")

    store = _build_index(chunks)

    with _STATE_LOCK:
        _RAG_STATE["url"] = url
        _RAG_STATE["source"] = source
        _RAG_STATE["transcript"] = transcript
        _RAG_STATE["chunks"] = chunks
        _RAG_STATE["store"] = store

    return {
        "status": "ingested",
        "source": source,
        "characters": len(transcript),
        "chunks": len(chunks),
    }


@app.post("/ask")
def ask_question(payload: AskRequest) -> dict[str, Any]:
    question = (payload.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    with _STATE_LOCK:
        chunks = list(_RAG_STATE["chunks"])
        store = _RAG_STATE["store"]

    if not chunks or store is None:
        raise HTTPException(
            status_code=400,
            detail="No video transcript ingested yet. Call /ingest first.",
        )

    context_chunks = _retrieve_context(store, chunks, question)
    answer = _generate_answer(question, context_chunks)

    return {
        "answer": answer,
        "question": question,
        "context_chunks": len(context_chunks),
    } 