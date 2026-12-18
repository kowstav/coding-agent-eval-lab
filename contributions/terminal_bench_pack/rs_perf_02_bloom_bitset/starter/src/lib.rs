pub struct BloomFilter {
    seen: Vec<Vec<u8>>,
}

impl BloomFilter {
    pub fn new(_num_bits: usize, _num_hashes: usize) -> Self {
        Self { seen: Vec::new() }
    }

    pub fn insert(&mut self, item: &[u8]) {
        if !self.might_contain(item) {
            self.seen.push(item.to_vec());
        }
    }

    pub fn might_contain(&self, item: &[u8]) -> bool {
        self.seen.iter().any(|x| x.as_slice() == item)
    }
}
