import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()


class RAGChain:
    def __init__(self, model: str | None = None):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY missing hai. Project root ki .env file check karein.")
        self.client = Groq(api_key=api_key)
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def answer(self, question: str, contexts: list[str]) -> str:
        context_block = "\n\n---\n\n".join(contexts) if contexts else "No transcript context found."
        prompt = (
            "You are a helpful YouTube video assistant. Answer strictly using the provided "
            "transcript context in clear Hinglish/English matching the user's question. "
            "If the context does not contain the answer, say so clearly.\n\n"
            f"Context:\n{context_block}\n\n"
            f"Question: {question}"
        )

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip() 