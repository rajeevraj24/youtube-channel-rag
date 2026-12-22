import uuid
import chromadb
from sentence_transformers import SentenceTransformer


class EmbeddingStore:
    def __init__(self, collection_name: str = "youtube_rag", persist_dir: str = "chroma_db"):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def add_chunks(self, chunks: list[str], source_url: str):
        embeddings = self.model.encode(chunks, normalize_embeddings=True).tolist()
        ids = [f"{uuid.uuid4()}" for _ in chunks]
        metadatas = [{"source": source_url} for _ in chunks]
        self.collection.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)

    def query(self, question: str, top_k: int = 4) -> list[str]:
        q_emb = self.model.encode([question], normalize_embeddings=True).tolist()
        res = self.collection.query(query_embeddings=q_emb, n_results=top_k)
        return res["documents"][0] if res["documents"] else []