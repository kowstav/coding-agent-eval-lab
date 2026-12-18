import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from search_index import InvertedSearchIndex


def test_basic_bm25() -> None:
    idx = InvertedSearchIndex([(1, "rust memory safety"), (2, "python async io"), (3, "rust cargo workspace")])
    hits = idx.query("rust workspace", top_k=2)
    assert hits[0][0] == 3
