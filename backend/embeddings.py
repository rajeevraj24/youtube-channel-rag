import json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class EmbeddingStore:
    def __init__(self, collection_name: str = "youtube_rag", persist_dir: str = "chroma_db"):
        self.persist_path = Path(persist_dir) / f"{collection_name}_tfidf.json"
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)

        self.documents: list[str] = []
        self.sources: list[str] = []
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = None

        self._load()

    def _load(self):
        if not self.persist_path.exists():
            return
        data = json.loads(self.persist_path.read_text(encoding="utf-8"))
        self.documents = data.get("documents", [])
        self.sources = data.get("sources", [])
        self._rebuild_index()

    def _save(self):
        payload = {
            "documents": self.documents,
            "sources": self.sources,
        }
        self.persist_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def _rebuild_index(self):
        if self.documents:
            self.matrix = self.vectorizer.fit_transform(self.documents)
        else:
            self.matrix = None

    def add_chunks(self, chunks: list[str], source_url: str):
        clean_chunks = [c.strip() for c in chunks if c and c.strip()]
        if not clean_chunks:
            return
        self.documents.extend(clean_chunks)
        self.sources.extend([source_url] * len(clean_chunks))
        self._rebuild_index()
        self._save()

    def query(self, question: str, top_k: int = 4) -> list[str]:
        if not self.documents or self.matrix is None:
            return []
        q_vec = self.vectorizer.transform([question])
        scores = cosine_similarity(q_vec, self.matrix).ravel()
        k = min(top_k, len(self.documents))
        top_indices = np.argsort(scores)[::-1][:k]
        return [self.documents[i] for i in top_indices if scores[i] > 0] 