import pathlib, sys
GOLD = '''use std::cmp::Reverse;
use std::collections::BinaryHeap;

pub fn merge_k_sorted(lists: &[Vec<i64>]) -> Vec<i64> {
    let total: usize = lists.iter().map(|v| v.len()).sum();
    let mut out = Vec::with_capacity(total);
    let mut heap: BinaryHeap<Reverse<(i64, usize, usize)>> = BinaryHeap::with_capacity(lists.len());
    for (k, v) in lists.iter().enumerate() {
        if !v.is_empty() {
            heap.push(Reverse((v[0], k, 0)));
        }
    }
    while let Some(Reverse((val, k, idx))) = heap.pop() {
        out.push(val);
        let nxt = idx + 1;
        if nxt < lists[k].len() {
            heap.push(Reverse((lists[k][nxt], k, nxt)));
        }
    }
    out
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
