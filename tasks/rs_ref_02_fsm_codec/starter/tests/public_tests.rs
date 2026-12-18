use rs_ref_02_fsm_codec::{Frame, TlvDecoder};

#[test]
fn test_single_full_frame() {
    let mut dec = TlvDecoder::new(64);
    let mut wire = vec![7u8];
    wire.extend_from_slice(&3u32.to_be_bytes());
    wire.extend_from_slice(b"abc");
    assert_eq!(dec.feed(&wire).unwrap(), vec![Frame { tag: 7, payload: b"abc".to_vec() }]);
}
