pub fn merge_k_sorted(lists: &[Vec<i64>]) -> Vec<i64> {
    let mut ptrs = vec![0usize; lists.len()];
    let total: usize = lists.iter().map(|v| v.len()).sum();
    let mut out = Vec::with_capacity(total);
    while out.len() < total {
        let mut best_k = None;
        let mut best_val = i64::MAX;
        for (k, v) in lists.iter().enumerate() {
            if ptrs[k] < v.len() && (best_k.is_none() || v[ptrs[k]] < best_val) {
                best_val = v[ptrs[k]];
                best_k = Some(k);
            }
        }
        let k = best_k.unwrap();
        out.push(best_val);
        ptrs[k] += 1;
    }
    out
}
