import math, re
from collections import Counter
from typing import List, Sequence, Tuple


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class InvertedSearchIndex:
    def __init__(self, docs: Sequence[Tuple[int, str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.docs = [(doc_id, tokenize(txt)) for doc_id, txt in docs]
        self.n_docs = len(self.docs)
        self.avgdl = sum(len(toks) for _, toks in self.docs) / max(self.n_docs, 1)

    def query(self, text: str, top_k: int = 5) -> List[Tuple[int, float]]:
        q_toks = tokenize(text)
        if not q_toks or not self.docs:
            return []
        df = Counter()
        tfs = []
        for doc_id, toks in self.docs:
            c = Counter(toks)
            tfs.append((doc_id, len(toks), c))
            for w in c:
                df[w] += 1
        scored: List[Tuple[int, float]] = []
        for doc_id, dl, c in tfs:
            s = 0.0
            norm = self.k1 * (1.0 - self.b + self.b * (dl / max(self.avgdl, 1.0)))
            for qt in q_toks:
                tf = c.get(qt, 0)
                if tf > 0:
                    idf = math.log(1.0 + (self.n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
                    s += idf * (tf * (self.k1 + 1.0)) / (tf + norm)
            if s > 0.0:
                scored.append((doc_id, s))
        scored.sort(key=lambda kv: (-kv[1], kv[0]))
        return scored[:top_k]
