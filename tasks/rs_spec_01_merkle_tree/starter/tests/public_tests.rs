use rs_spec_01_merkle_tree::{verify_proof, MerkleTree};

#[test]
fn test_merkle_smoke() {
    let leaves: [&[u8]; 2] = [b"tx1", b"tx2"];
    let t = MerkleTree::build(&leaves);
    let root = t.root().unwrap();
    let pf = t.proof(0).unwrap();
    assert!(verify_proof(b"tx1", &pf, root));
}
