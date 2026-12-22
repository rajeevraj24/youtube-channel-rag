# YouTube Channel RAG

A full-stack Retrieval-Augmented Generation (RAG) web app that lets you paste a YouTube video URL, extract its transcript, and ask questions about the video in Hinglish or English.

## Tech Stack
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Transcript Loader:** `youtube-transcript-api`
- **Retrieval:** Lightweight TF-IDF + Cosine Similarity (`scikit-learn`, `numpy`) with JSON persistence — optimized for free-tier 512 MB RAM hosting (e.g., Render)
- **LLM:** Groq API (`openai/gpt-oss-120b` by default, configurable via `GROQ_MODEL`)
- **Frontend:** Vanilla HTML, CSS, JavaScript

## Features
- Extract YouTube transcripts (`en` / `hi` fallback)
- Chunk and index transcripts locally without heavy ML dependencies
- Ask context-grounded questions with source snippets returned
- Lightweight `/health` endpoint for deployment checks

## Local Setup

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt