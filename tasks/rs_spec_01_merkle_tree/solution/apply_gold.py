import pathlib, sys
GOLD = '''#[derive(Debug, Clone, Eq, PartialEq)]
pub struct ProofStep {
    pub sibling: [u8; 32],
    pub sibling_is_left: bool,
}

fn hash_with_domain(domain: u8, chunks: &[&[u8]]) -> [u8; 32] {
    let mut state: [u64; 4] = [
        0x6a09e667f3bcc908,
        0xbb67ae8584caa73b,
        0x3c6ef372fe94f82b,
        0xa54ff53a5f1d36f1,
    ];
    let primes: [u64; 4] = [
        0x100000001b3,
        0xbf58476d1ce4e5b9,
        0x94d049bb133111eb,
        0xd6e8feb86659fd93,
    ];
    let mut mix_byte = |b: u8, pos: usize| {
        for lane in 0..4 {
            state[lane] ^= (b as u64).wrapping_add((pos as u64).wrapping_mul(lane as u64 + 1));
            state[lane] = state[lane].wrapping_mul(primes[lane]).rotate_left(((lane * 7 + 5) % 64) as u32);
        }
    };
    mix_byte(domain, 0);
    let mut pos = 1usize;
    for chunk in chunks {
        for &b in *chunk {
            mix_byte(b, pos);
            pos += 1;
        }
    }
    let mut out = [0u8; 32];
    for lane in 0..4 {
        let final_v = state[lane] ^ (state[(lane + 1) % 4].rotate_right(17));
        out[lane * 8..(lane + 1) * 8].copy_from_slice(&final_v.to_le_bytes());
    }
    out
}

pub fn hash_leaf(data: &[u8]) -> [u8; 32] {
    hash_with_domain(0x00, &[data])
}

pub fn hash_node(left: &[u8; 32], right: &[u8; 32]) -> [u8; 32] {
    hash_with_domain(0x01, &[left, right])
}

pub struct MerkleTree {
    levels: Vec<Vec<[u8; 32]>>,
}

impl MerkleTree {
    pub fn build(leaves: &[&[u8]]) -> Self {
        if leaves.is_empty() {
            return Self { levels: Vec::new() };
        }
        let mut cur: Vec<[u8; 32]> = leaves.iter().map(|d| hash_leaf(d)).collect();
        let mut levels = vec![cur.clone()];
        while cur.len() > 1 {
            let mut next = Vec::with_capacity((cur.len() + 1) / 2);
            let mut i = 0;
            while i < cur.len() {
                let left = cur[i];
                let right = if i + 1 < cur.len() { cur[i + 1] } else { cur[i] };
                next.push(hash_node(&left, &right));
                i += 2;
            }
            levels.push(next.clone());
            cur = next;
        }
        Self { levels }
    }

    pub fn root(&self) -> Option<[u8; 32]> {
        self.levels.last().and_then(|lvl| lvl.first().copied())
    }

    pub fn proof(&self, index: usize) -> Option<Vec<ProofStep>> {
        if self.levels.is_empty() || index >= self.levels[0].len() {
            return None;
        }
        let mut idx = index;
        let mut steps = Vec::new();
        for lvl in 0..(self.levels.len() - 1) {
            let nodes = &self.levels[lvl];
            let (sib, sib_left) = if idx % 2 == 0 {
                let r = if idx + 1 < nodes.len() { nodes[idx + 1] } else { nodes[idx] };
                (r, false)
            } else {
                (nodes[idx - 1], true)
            };
            steps.push(ProofStep { sibling: sib, sibling_is_left: sib_left });
            idx /= 2;
        }
        Some(steps)
    }
}

pub fn verify_proof(leaf: &[u8], proof: &[ProofStep], expected_root: [u8; 32]) -> bool {
    let mut cur = hash_leaf(leaf);
    for step in proof {
        cur = if step.sibling_is_left {
            hash_node(&step.sibling, &cur)
        } else {
            hash_node(&cur, &step.sibling)
        };
    }
    cur == expected_root
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
