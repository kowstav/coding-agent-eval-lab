import pathlib, sys
GOLD = '''use std::collections::{BTreeMap, HashSet};

fn fnv64(s: &str) -> u64 {
    let mut h: u64 = 0xcbf29ce484222325;
    for b in s.bytes() {
        h ^= b as u64;
        h = h.wrapping_mul(0x100000001b3);
    }
    // Murmur finalizer avalanche
    h ^= h >> 33;
    h = h.wrapping_mul(0xff51afd7ed558ccd);
    h ^= h >> 33;
    h = h.wrapping_mul(0xc4ceb9fe1a85ec53);
    h ^ (h >> 33)
}

pub struct HashRing {
    vnodes: usize,
    ring: BTreeMap<u64, String>,
    nodes: HashSet<String>,
}

impl HashRing {
    pub fn new(vnodes_per_node: usize) -> Self {
        assert!(vnodes_per_node > 0, "vnodes_per_node must be > 0");
        Self {
            vnodes: vnodes_per_node,
            ring: BTreeMap::new(),
            nodes: HashSet::new(),
        }
    }

    pub fn add_node(&mut self, node_id: &str) {
        if !self.nodes.insert(node_id.to_string()) {
            return;
        }
        for i in 0..self.vnodes {
            let h = fnv64(&format!("{node_id}#{i}"));
            self.ring.insert(h, node_id.to_string());
        }
    }

    pub fn remove_node(&mut self, node_id: &str) {
        if !self.nodes.remove(node_id) {
            return;
        }
        self.ring.retain(|_, v| v != node_id);
    }

    pub fn get_node(&self, key: &str) -> Option<&str> {
        if self.ring.is_empty() {
            return None;
        }
        let kh = fnv64(key);
        if let Some((_, node)) = self.ring.range(kh..).next() {
            return Some(node.as_str());
        }
        self.ring.values().next().map(|s| s.as_str())
    }
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
