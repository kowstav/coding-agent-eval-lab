use rs_perf_01_kway_merge::merge_k_sorted;

#[test]
fn test_small_merge() {
    let lists = vec![vec![1, 5, 9], vec![], vec![2, 3, 10], vec![0, 5]];
    assert_eq!(merge_k_sorted(&lists), vec![0, 1, 2, 3, 5, 5, 9, 10]);
}
