use rs_dbg_01_ringbuf_wrap::RingBuffer;

#[test]
fn test_push_pop_no_wrap() {
    let mut rb = RingBuffer::new(3);
    assert_eq!(rb.push_overwrite(10), None);
    assert_eq!(rb.push_overwrite(20), None);
    assert_eq!(rb.pop(), Some(10));
    assert_eq!(rb.pop(), Some(20));
    assert_eq!(rb.pop(), None);
}
