#[derive(Debug, Clone, Eq, PartialEq)]
pub struct ProofStep {
    pub sibling: [u8; 32],
    pub sibling_is_left: bool,
}

pub struct MerkleTree;

impl MerkleTree {
    pub fn build(_leaves: &[&[u8]]) -> Self {
        Self
    }

    pub fn root(&self) -> Option<[u8; 32]> {
        None
    }

    pub fn proof(&self, _index: usize) -> Option<Vec<ProofStep>> {
        None
    }
}

pub fn verify_proof(_leaf: &[u8], _proof: &[ProofStep], _expected_root: [u8; 32]) -> bool {
    false
}
