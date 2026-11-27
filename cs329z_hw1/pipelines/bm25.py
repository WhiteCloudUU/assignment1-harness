"""Problem 1.3: build and search a BM25 inverted index.

Use the provided tokenizer, Lucene IDF, k1=1.5, and b=0.75. Search only the
postings for distinct query terms and break score ties by lower document id.
"""

import math
from collections import Counter, defaultdict

from cs329z_hw1.tokenizer import tokenize


K1 = 1.5
B = 0.75


def build_bm25(docs: list[str]) -> dict:
    postings = defaultdict(list)
    lengths = []

    for doc_id, doc in enumerate(docs):
        tokens = tokenize(doc)
        lengths.append(len(tokens))
        for term, count in Counter(tokens).items():
            postings[term].append((doc_id, count))

    return {
        "postings": dict(postings),
        "lengths": lengths,
        "count": len(docs),
        "avg_length": sum(lengths) / len(docs) if docs else 0.0,
    }


def search_bm25(index: dict, query: str, k: int) -> list[tuple[int, float]]:
    if k <= 0:
        return []

    scores = defaultdict(float)
    postings = index["postings"]
    lengths = index["lengths"]
    total = index["count"]
    avg_length = index["avg_length"]

    for term in set(tokenize(query)):
        matches = postings.get(term, [])
        if not matches:
            continue

        idf = math.log((total - len(matches) + 0.5) / (len(matches) + 0.5) + 1)
        for doc_id, frequency in matches:
            normalizer = K1 * (1 - B + B * lengths[doc_id] / avg_length)
            scores[doc_id] += idf * frequency * (K1 + 1) / (frequency + normalizer)

    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:k]
