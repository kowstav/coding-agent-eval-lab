pub struct RingBuffer<T> {
    buf: Vec<Option<T>>,
    cap: usize,
    head: usize,
    len: usize,
}

impl<T> RingBuffer<T> {
    pub fn new(cap: usize) -> Self {
        let mut buf = Vec::with_capacity(cap);
        for _ in 0..cap {
            buf.push(None);
        }
        Self { buf, cap, head: 0, len: 0 }
    }

    pub fn len(&self) -> usize {
        self.len
    }

    pub fn is_empty(&self) -> bool {
        self.len == 0
    }

    pub fn push_overwrite(&mut self, val: T) -> Option<T> {
        let tail = (self.head + self.len) % self.cap;
        let old = self.buf[tail].take();
        self.buf[tail] = Some(val);
        if self.len < self.cap {
            self.len += 1;
        }
        old
    }

    pub fn pop(&mut self) -> Option<T> {
        if self.len == 0 {
            return None;
        }
        let item = self.buf[self.head].take();
        self.head = (self.head + 1) % self.cap;
        self.len -= 1;
        item
    }

    pub fn peek_nth(&self, idx: usize) -> Option<&T> {
        if idx >= self.len {
            return None;
        }
        self.buf[(self.head + idx) % self.cap].as_ref()
    }

    pub fn drain_vec(&mut self) -> Vec<T> {
        let mut out = Vec::new();
        while let Some(v) = self.pop() {
            out.push(v);
        }
        out
    }
}
