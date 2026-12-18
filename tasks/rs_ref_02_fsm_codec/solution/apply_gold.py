import pathlib, sys
GOLD = '''#[derive(Debug, Clone, Eq, PartialEq)]
pub struct Frame {
    pub tag: u8,
    pub payload: Vec<u8>,
}

#[derive(Debug, Clone, Eq, PartialEq)]
pub enum CodecError {
    FrameTooLarge(usize),
}

enum State {
    Header,
    Payload { tag: u8, len: usize },
}

pub struct TlvDecoder {
    max_frame_len: usize,
    buf: Vec<u8>,
    state: State,
}

impl TlvDecoder {
    pub fn new(max_frame_len: usize) -> Self {
        Self {
            max_frame_len,
            buf: Vec::new(),
            state: State::Header,
        }
    }

    pub fn feed(&mut self, chunk: &[u8]) -> Result<Vec<Frame>, CodecError> {
        self.buf.extend_from_slice(chunk);
        let mut out = Vec::new();
        loop {
            match self.state {
                State::Header => {
                    if self.buf.len() < 5 {
                        break;
                    }
                    let tag = self.buf[0];
                    let len = u32::from_be_bytes([self.buf[1], self.buf[2], self.buf[3], self.buf[4]]) as usize;
                    if len > self.max_frame_len {
                        self.buf.clear();
                        return Err(CodecError::FrameTooLarge(len));
                    }
                    self.buf.drain(..5);
                    if len == 0 {
                        out.push(Frame { tag, payload: Vec::new() });
                    } else {
                        self.state = State::Payload { tag, len };
                    }
                }
                State::Payload { tag, len } => {
                    if self.buf.len() < len {
                        break;
                    }
                    let payload: Vec<u8> = self.buf.drain(..len).collect();
                    out.push(Frame { tag, payload });
                    self.state = State::Header;
                }
            }
        }
        Ok(out)
    }
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
