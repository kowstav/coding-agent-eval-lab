#[derive(Debug, Clone, Eq, PartialEq)]
pub struct Frame {
    pub tag: u8,
    pub payload: Vec<u8>,
}

#[derive(Debug, Clone, Eq, PartialEq)]
pub enum CodecError {
    FrameTooLarge(usize),
}

pub struct TlvDecoder {
    max_frame_len: usize,
}

impl TlvDecoder {
    pub fn new(max_frame_len: usize) -> Self {
        Self { max_frame_len }
    }

    pub fn feed(&mut self, chunk: &[u8]) -> Result<Vec<Frame>, CodecError> {
        let tag = chunk[0];
        let len = u32::from_be_bytes([chunk[1], chunk[2], chunk[3], chunk[4]]) as usize;
        if len > self.max_frame_len {
            return Err(CodecError::FrameTooLarge(len));
        }
        Ok(vec![Frame { tag, payload: chunk[5..5 + len].to_vec() }])
    }
}
