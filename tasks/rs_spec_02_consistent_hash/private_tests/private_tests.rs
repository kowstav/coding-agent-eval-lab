use rs_spec_02_consistent_hash::HashRing;
use std::collections::HashMap;

#[test]
fn test_minimal_disruption_on_add_and_remove() {
    let mut ring = HashRing::new(64);
    assert_eq!(ring.get_node("any"), None);
    ring.add_node("n1");
    ring.add_node("n2");
    ring.add_node("n3");

    let keys: Vec<String> = (0..600).map(|i| format!("key-{i}")).collect();
    let before: HashMap<String, String> = keys
        .iter()
        .map(|k| (k.clone(), ring.get_node(k).unwrap().to_string()))
        .collect();

    ring.add_node("n4");
    let moved_add = keys
        .iter()
        .filter(|k| ring.get_node(k).unwrap() != before[*k])
        .count();
    assert!(moved_add > 20 && moved_add < 300, "Unexpected add churn: {moved_add}/600");

    ring.remove_node("n4");
    for k in &keys {
        assert_eq!(ring.get_node(k).unwrap(), before[k]);
    }
}
