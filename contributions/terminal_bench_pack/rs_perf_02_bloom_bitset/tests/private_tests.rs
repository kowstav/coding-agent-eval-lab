use rs_perf_02_bloom_bitset::BloomFilter;
use std::time::Instant;

#[test]
#[should_panic]
fn test_zero_bits_panics() {
    let _ = BloomFilter::new(0, 4);
}

#[test]
fn test_bloom_scale_fpr_and_latency() {
    let mut bf = BloomFilter::new(800_000, 7);
    for i in 0..50_000u64 {
        bf.insert(&i.to_le_bytes());
    }
    for i in 0..50_000u64 {
        assert!(bf.might_contain(&i.to_le_bytes()));
    }
    let t0 = Instant::now();
    let mut fps = 0usize;
    for i in 100_000..120_000u64 {
        if bf.might_contain(&i.to_le_bytes()) {
            fps += 1;
        }
    }
    let ms = t0.elapsed().as_secs_f64() * 1000.0;
    assert!(fps < 400, "False positive rate too high: {fps}/20000");
    assert!(ms < 100.0, "Lookups too slow: {ms:.2} ms");
}
