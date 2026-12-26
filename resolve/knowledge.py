import re
from hashlib import blake2s
from pathlib import Path

import faiss
import numpy as np
from langchain_core.tools import tool


def ingest():
    for path in sorted(Path(__file__).parents[1].joinpath("runbooks").glob("*.md")):
        for chunk in path.read_text(encoding="utf8").split("\n## ")[1:]:
            title, rule, body = chunk.strip().split("\n", 2)
            status, signal, action, cause = rule.split(" | ")
            yield dict(
                source=path.name + "#" + title,
                text=body,
                status=int(status),
                signal=signal,
                action=action,
                cause=cause,
            )


BOOK = list(ingest())


def embed(texts: list[str]) -> np.ndarray:
    vectors = np.zeros((len(texts), 2048), dtype="float32")
    for row, text in zip(vectors, texts):
        for word in set(re.findall(r"\w+", text.lower())):
            row[
                int.from_bytes(blake2s(word.encode(), digest_size=2).digest(), "little")
                % 2048
            ] = 1
    faiss.normalize_L2(vectors)
    return vectors


@tool
def retrieve(query: str, history: list[dict], status: int | None = None) -> list[dict]:
    """Rank runbook chunks and reviewed incidents with local hashed token vectors."""
    docs = [d for d in BOOK + history if status is None or d["status"] == status]
    if not docs:
        return []
    index = faiss.IndexFlatIP(2048)
    index.add(embed([" ".join(map(str, d.values())) for d in docs]))
    scores, ids = index.search(
        embed([query]), min(7 if status is not None else 5, len(docs))
    )
    return [
        dict(docs[i], score=round(float(s), 3))
        for i, s in zip(ids[0], scores[0])
        if s > 0
    ]
