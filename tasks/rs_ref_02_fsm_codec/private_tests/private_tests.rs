use rs_ref_02_fsm_codec::{CodecError, Frame, TlvDecoder};

fn enc(tag: u8, data: &[u8]) -> Vec<u8> {
    let mut v = vec![tag];
    v.extend_from_slice(&(data.len() as u32).to_be_bytes());
    v.extend_from_slice(data);
    v
}

#[test]
fn test_byte_by_byte_fragmentation_and_multi_frame() {
    let mut wire = enc(1, b"hello");
    wire.extend_from_slice(&enc(2, b""));
    wire.extend_from_slice(&enc(9, b"world!"));

    let mut dec = TlvDecoder::new(16);
    let mut got = Vec::new();
    for b in wire {
        got.extend(dec.feed(&[b]).unwrap());
    }
    assert_eq!(
        got,
        vec![
            Frame { tag: 1, payload: b"hello".to_vec() },
            Frame { tag: 2, payload: vec![] },
            Frame { tag: 9, payload: b"world!".to_vec() },
        ]
    );
}

#[test]
fn test_oversize_rejected() {
    let mut dec = TlvDecoder::new(4);
    let bad = enc(3, b"12345");
    assert_eq!(dec.feed(&bad), Err(CodecError::FrameTooLarge(5)));
}
