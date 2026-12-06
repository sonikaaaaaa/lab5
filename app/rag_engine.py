import os
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KB_PATH = os.path.join(os.path.dirname(__file__), "..", "knowledge_base", "sales_regulations.md")

class SalesRAGAssistant:
    def __init__(self, kb_path: str = KB_PATH):
        with open(kb_path, "r", encoding="utf-8") as f:
            raw_text = f.read()

        sections = [s.strip() for s in raw_text.split("## ") if s.strip()]
        self.chunks = []
        for sec in sections:
            lines = sec.splitlines()
            title = lines[0].strip()
            body = " ".join(line.strip() for line in lines[1:] if line.strip())
            self.chunks.append({"title": title, "text": body, "full": f"{title}: {body}"})

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2))
        self.chunk_vectors = self.vectorizer.fit_transform([c["full"] for c in self.chunks])

    def retrieve_and_generate(self, query: str, top_k: int = 2) -> dict:
        if not query or not query.strip():
            return {
                "answer": "Введіть запитання щодо знижок, підбору автозапчастин або умов доставки.",
                "sources": [],
            }

        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.chunk_vectors).flatten()
        top_indices = similarities.argsort()[::-1][:top_k]

        retrieved = []
        for idx in top_indices:
            if similarities[idx] > 0.05:
                retrieved.append({
                    "title": self.chunks[idx]["title"],
                    "text": self.chunks[idx]["text"],
                    "score": round(float(similarities[idx]), 3),
                })

        if not retrieved:
            return {
                "answer": (
                    "У корпоративній базі знань не знайдено точного регламенту за цим запитом. "
                    "Рекомендується перевірити наявність аналогів у каталозі або узгодити умови зі старшим менеджером."
                ),
                "sources": [],
            }

        recommendation_parts = ["**Рекомендація на основі регламенту відділу збуту:**\n"]
        for item in retrieved:
            sentences = re.split(r"(?<=[.!?])\s+", item["text"])
            summary = " ".join(sentences[:2])
            recommendation_parts.append(f"- **Згідно з розділом «{item['title']}»:** {summary}")

        return {
            "answer": "\n".join(recommendation_parts),
            "sources": retrieved,
        }