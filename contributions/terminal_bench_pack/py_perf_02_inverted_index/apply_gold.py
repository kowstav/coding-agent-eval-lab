import pathlib, sys
GOLD = '''import math, re
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class InvertedSearchIndex:
    def __init__(self, docs: Sequence[Tuple[int, str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.n_docs = len(docs)
        self.doc_len: Dict[int, int] = {}
        self.postings: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        total_len = 0
        for doc_id, txt in docs:
            toks = tokenize(txt)
            self.doc_len[doc_id] = len(toks)
            total_len += len(toks)
            for term, tf in Counter(toks).items():
                self.postings[term].append((doc_id, tf))
        self.avgdl = total_len / max(self.n_docs, 1)
        self.idf: Dict[str, float] = {
            term: math.log(1.0 + (self.n_docs - len(plist) + 0.5) / (len(plist) + 0.5))
            for term, plist in self.postings.items()
        }

    def query(self, text: str, top_k: int = 5) -> List[Tuple[int, float]]:
        q_toks = tokenize(text)
        if not q_toks or self.n_docs == 0:
            return []
        scores: Dict[int, float] = defaultdict(float)
        denom_base = self.k1 * (1.0 - self.b)
        denom_scale = self.k1 * self.b / max(self.avgdl, 1.0)
        for qt in q_toks:
            plist = self.postings.get(qt)
            if not plist:
                continue
            idf = self.idf[qt]
            for doc_id, tf in plist:
                norm = denom_base + denom_scale * self.doc_len[doc_id]
                scores[doc_id] += idf * (tf * (self.k1 + 1.0)) / (tf + norm)
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return ranked[:top_k]
'''
pathlib.Path(sys.argv[1], "search_index.py").write_text(GOLD, encoding="utf-8")
