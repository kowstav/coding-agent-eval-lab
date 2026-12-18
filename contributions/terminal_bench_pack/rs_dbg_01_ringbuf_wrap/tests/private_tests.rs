use rs_dbg_01_ringbuf_wrap::RingBuffer;

#[test]
#[should_panic]
fn test_zero_cap_panics() {
    let _rb: RingBuffer<i32> = RingBuffer::new(0);
}

#[test]
fn test_wraparound_overwrite_and_peek() {
    let mut rb = RingBuffer::new(3);
    assert_eq!(rb.push_overwrite(1), None);
    assert_eq!(rb.push_overwrite(2), None);
    assert_eq!(rb.push_overwrite(3), None);
    assert_eq!(rb.push_overwrite(4), Some(1));
    assert_eq!(rb.push_overwrite(5), Some(2));
    assert_eq!(rb.len(), 3);
    assert_eq!(rb.peek_nth(0), Some(&3));
    assert_eq!(rb.peek_nth(1), Some(&4));
    assert_eq!(rb.peek_nth(2), Some(&5));
    assert_eq!(rb.peek_nth(3), None);
    assert_eq!(rb.drain_vec(), vec![3, 4, 5]);
    assert!(rb.is_empty());
    assert_eq!(rb.push_overwrite(99), None);
    assert_eq!(rb.pop(), Some(99));
}
