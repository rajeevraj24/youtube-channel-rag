<<<<<<< HEAD
=======

>>>>>>> c94fec6c51393f4fc7f0e8088060fe6c62a0f3a2
# YouTube Channel RAG

A full-stack Retrieval-Augmented Generation (RAG) web app built with FastAPI, TF-IDF + cosine similarity retrieval, and Groq LLM, served with a vanilla HTML/CSS/JS frontend and designed to run within Render Free's 512 MiB RAM limit.

## Architecture


youtube-channel-rag/
├── backend/
│   ├── server.py          # FastAPI routes (/health, /ingest, /ask) & static serving
│   ├── youtube_loader.py  # Supadata API loader with youtube-transcript-api fallback
│   ├── chunking.py        # Transcript chunking pipeline
│   ├── embeddings.py      # TF-IDF + cosine similarity store
│   └── rag_chain.py       # Grounded Q&A chain backed by Groq
├── frontend/
│   ├── index.html         # Two-column YouTube-style UI + manual transcript fallback
│   ├── style.css          # Responsive dark theme & chat layout
│   └── app.js             # Client state, preview, ingest & Q&A controller
├── requirements.txt       # Python dependencies
└── README.md              # This file



## Quick Start

### Prerequisites

* Python 3.10+
* `pip`
* A `GROQ_API_KEY`
* Optional: A `SUPADATA_API_KEY` (recommended on cloud hosts to bypass datacenter IP blocks)

### Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set environment variables
export GROQ_API_KEY="your_groq_api_key"
export SUPADATA_API_KEY="your_supadata_api_key" # optional

# 3. Start the server
uvicorn backend.server:app --reload --port 8000



Open `http://localhost:8000` in your browser.

## Features

### Transcript Loading & Fallback

* Supadata API (primary on cloud): Fetches transcripts via `SUPADATA_API_KEY` to avoid datacenter `403` blocks.
* Local loader fallback: Uses `youtube-transcript-api` when no API key is configured.
* Manual transcript box: Allows pasting a transcript directly in the UI and ingesting it through `POST /ingest` if automatic fetching fails.

### RAG & Web UI

* Chunking & Retrieval: Splits transcripts into chunks and retrieves relevant passages with TF-IDF and cosine similarity.
* Grounded Q&A: Sends retrieved context and the user question to Groq via `POST /ask`.
* Player & Chat Workspace: Embedded YouTube preview, thumbnail metadata, chunk count status, keyboard `Enter` to send, and chat/transcript clear controls.

## Deployment (Render Free)

1. Push the repository to GitHub.
2. Create a Render Web Service pointing to the repo.
3. Add `GROQ_API_KEY` (and `SUPADATA_API_KEY` if using automated cloud fetching) in **Environment**.
4. Verify `GET /health` returns `{"status":"ok"}`.

## File Guide

| File | Purpose |
| --- | --- |
| `backend/server.py` | FastAPI app, request models, `/health`, `/ingest`, and `/ask` endpoints |
| `backend/youtube_loader.py` | Transcript extraction via Supadata API with local fallback |
| `backend/chunking.py` | Text chunking before indexing |
| `backend/embeddings.py` | Lightweight TF-IDF retrieval store |
| `backend/rag_chain.py` | Prompting and Groq response generation |
| `frontend/index.html` | UI markup, player slot, manual transcript box, and chat panel |
| `frontend/style.css` | Dark styling and responsive two-column layout |
| `frontend/app.js` | API calls, ingest state tracking, and message rendering |

```

<<<<<<< HEAD
``` 
=======
```
>>>>>>> c94fec6c51393f4fc7f0e8088060fe6c62a0f3a2
