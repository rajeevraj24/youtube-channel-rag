# YouTube Channel RAG

FastAPI-based YouTube video Q&A app with a YouTube-inspired dark UI, embedded video player, and independent frontend chat history.

## Tech Stack
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Transcripts:** `youtube-transcript-api`
- **Embeddings & Vector DB:** SentenceTransformers (`all-MiniLM-L6-v2`), ChromaDB
- **LLM:** Groq (`openai/gpt-oss-120b`)
- **Frontend:** HTML, CSS, Vanilla JavaScript

## Architecture Notes
- Chat history is kept in the UI for the session, while `/ask` sends single-turn/standalone context queries without stuffing full chat history into the LLM payload.
- Frontend includes lightweight formatting (including `**bold**` rendering) and inline error handling.

## Setup & Run Locally
```bash
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Add your GROQ_API_KEY in .env
uvicorn backend.server:app --reload --port 8000 