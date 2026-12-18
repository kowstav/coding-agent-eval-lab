use rs_spec_02_consistent_hash::HashRing;

#[test]
fn test_ring_smoke() {
    let mut ring = HashRing::new(16);
    ring.add_node("node-a");
    ring.add_node("node-b");
    assert!(ring.get_node("user:1").is_some());
}
