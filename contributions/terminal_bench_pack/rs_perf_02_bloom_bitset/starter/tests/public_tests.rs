use rs_perf_02_bloom_bitset::BloomFilter;

#[test]
fn test_bloom_smoke() {
    let mut bf = BloomFilter::new(1024, 4);
    bf.insert(b"hello");
    assert!(bf.might_contain(b"hello"));
    assert!(!bf.might_contain(b"world"));
}
