import pathlib, sys
GOLD = '''pub struct BloomFilter {
    words: Vec<u64>,
    num_bits: usize,
    num_hashes: usize,
}

fn hash_pair(item: &[u8]) -> (u64, u64) {
    let mut h1: u64 = 0xcbf29ce484222325;
    let mut h2: u64 = 0x84222325cbf29ce4;
    for &b in item {
        h1 ^= b as u64;
        h1 = h1.wrapping_mul(0x100000001b3);
        h2 ^= (b as u64).wrapping_add(0x9e3779b97f4a7c15);
        h2 = h2.wrapping_mul(0xbf58476d1ce4e5b9).rotate_left(13);
    }
    (h1, h2 | 1)
}

impl BloomFilter {
    pub fn new(num_bits: usize, num_hashes: usize) -> Self {
        assert!(num_bits > 0 && num_hashes > 0, "Invalid bloom parameters");
        let n_words = (num_bits + 63) / 64;
        Self {
            words: vec![0u64; n_words],
            num_bits,
            num_hashes,
        }
    }

    pub fn insert(&mut self, item: &[u8]) {
        let (h1, h2) = hash_pair(item);
        for i in 0..self.num_hashes {
            let bit = (h1.wrapping_add((i as u64).wrapping_mul(h2)) % (self.num_bits as u64)) as usize;
            self.words[bit >> 6] |= 1u64 << (bit & 63);
        }
    }

    pub fn might_contain(&self, item: &[u8]) -> bool {
        let (h1, h2) = hash_pair(item);
        for i in 0..self.num_hashes {
            let bit = (h1.wrapping_add((i as u64).wrapping_mul(h2)) % (self.num_bits as u64)) as usize;
            if (self.words[bit >> 6] & (1u64 << (bit & 63))) == 0 {
                return false;
            }
        }
        true
    }
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
