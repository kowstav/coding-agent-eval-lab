use rs_perf_01_kway_merge::merge_k_sorted;
use std::time::Instant;

#[test]
fn test_empty_and_negatives() {
    assert_eq!(merge_k_sorted(&[]), Vec::<i64>::new());
    let lists = vec![vec![i64::MIN, -10, 0], vec![-10, 5, i64::MAX]];
    assert_eq!(merge_k_sorted(&lists), vec![i64::MIN, -10, -10, 0, 5, i64::MAX]);
}

#[test]
fn test_kway_scale_perf() {
    let k = 800usize;
    let per = 1200usize;
    let lists: Vec<Vec<i64>> = (0..k)
        .map(|i| (0..per).map(|j| (j * k + i) as i64).collect())
        .collect();
    let t0 = Instant::now();
    let out = merge_k_sorted(&lists);
    let ms = t0.elapsed().as_secs_f64() * 1000.0;
    assert_eq!(out.len(), k * per);
    assert!(out.windows(2).all(|w| w[0] <= w[1]));
    assert!(ms < 250.0, "Too slow: {ms:.2} ms");
}
