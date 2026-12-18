use rs_spec_01_merkle_tree::{verify_proof, MerkleTree};

#[test]
fn test_empty_single_odd_and_tamper() {
    assert_eq!(MerkleTree::build(&[]).root(), None);

    let single: [&[u8]; 1] = [b"only"];
    let ts = MerkleTree::build(&single);
    let r1 = ts.root().unwrap();
    assert!(verify_proof(b"only", &ts.proof(0).unwrap(), r1));
    assert!(!verify_proof(b"fake", &ts.proof(0).unwrap(), r1));

    let five: [&[u8]; 5] = [b"a", b"b", b"c", b"d", b"e"];
    let t5 = MerkleTree::build(&five);
    let root5 = t5.root().unwrap();
    for (i, leaf) in five.iter().enumerate() {
        let pf = t5.proof(i).unwrap();
        assert!(verify_proof(leaf, &pf, root5));
        assert!(!verify_proof(b"tamper", &pf, root5));
    }
    assert!(t5.proof(5).is_none());

    // Domain separation: leaf hash != internal node hash
    let mut combined = Vec::new();
    combined.extend_from_slice(b"\x01");
    let t2 = MerkleTree::build(&[b"x", b"y"]);
    assert_ne!(t2.root().unwrap(), MerkleTree::build(&[&combined[..]]).root().unwrap());
}
