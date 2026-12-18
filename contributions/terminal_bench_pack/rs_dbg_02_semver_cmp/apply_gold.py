import pathlib, sys
GOLD = '''use std::cmp::Ordering;

#[derive(Debug, Clone)]
pub struct SemVer {
    pub major: u64,
    pub minor: u64,
    pub patch: u64,
    pub pre: Vec<String>,
    pub build: Option<String>,
}

fn parse_no_leading_zero(s: &str) -> Result<u64, String> {
    if s.is_empty() || !s.bytes().all(|b| b.is_ascii_digit()) {
        return Err(format!("invalid numeric component: {s}"));
    }
    if s.len() > 1 && s.starts_with('0') {
        return Err(format!("leading zero not allowed: {s}"));
    }
    s.parse::<u64>().map_err(|e| e.to_string())
}

fn valid_ident_chars(s: &str) -> bool {
    !s.is_empty() && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
}

impl SemVer {
    pub fn parse(input: &str) -> Result<Self, String> {
        let (core_pre, build) = match input.split_once('+') {
            Some((a, b)) => {
                if b.is_empty() || b.split('.').any(|seg| !valid_ident_chars(seg)) {
                    return Err("invalid build metadata".to_string());
                }
                (a, Some(b.to_string()))
            }
            None => (input, None),
        };
        let (core, pre) = match core_pre.split_once('-') {
            Some((a, b)) => {
                if b.is_empty() {
                    return Err("empty prerelease".to_string());
                }
                let mut ids = Vec::new();
                for seg in b.split('.') {
                    if !valid_ident_chars(seg) {
                        return Err("invalid prerelease identifier".to_string());
                    }
                    if seg.bytes().all(|c| c.is_ascii_digit()) && seg.len() > 1 && seg.starts_with('0') {
                        return Err("leading zero in numeric prerelease".to_string());
                    }
                    ids.push(seg.to_string());
                }
                (a, ids)
            }
            None => (core_pre, Vec::new()),
        };
        let parts: Vec<&str> = core.split('.').collect();
        if parts.len() != 3 {
            return Err("expected major.minor.patch".to_string());
        }
        Ok(Self {
            major: parse_no_leading_zero(parts[0])?,
            minor: parse_no_leading_zero(parts[1])?,
            patch: parse_no_leading_zero(parts[2])?,
            pre,
            build,
        })
    }
}

impl PartialEq for SemVer {
    fn eq(&self, other: &Self) -> bool {
        self.major == other.major
            && self.minor == other.minor
            && self.patch == other.patch
            && self.pre == other.pre
    }
}

impl Eq for SemVer {}

fn cmp_pre_ident(a: &str, b: &str) -> Ordering {
    let a_num = a.bytes().all(|c| c.is_ascii_digit());
    let b_num = b.bytes().all(|c| c.is_ascii_digit());
    match (a_num, b_num) {
        (true, true) => a.parse::<u64>().unwrap().cmp(&b.parse::<u64>().unwrap()),
        (true, false) => Ordering::Less,
        (false, true) => Ordering::Greater,
        (false, false) => a.cmp(b),
    }
}

impl Ord for SemVer {
    fn cmp(&self, other: &Self) -> Ordering {
        let base = (self.major, self.minor, self.patch).cmp(&(other.major, other.minor, other.patch));
        if base != Ordering::Equal {
            return base;
        }
        match (self.pre.is_empty(), other.pre.is_empty()) {
            (true, true) => Ordering::Equal,
            (true, false) => Ordering::Greater,
            (false, true) => Ordering::Less,
            (false, false) => {
                for (x, y) in self.pre.iter().zip(other.pre.iter()) {
                    let c = cmp_pre_ident(x, y);
                    if c != Ordering::Equal {
                        return c;
                    }
                }
                self.pre.len().cmp(&other.pre.len())
            }
        }
    }
}

impl PartialOrd for SemVer {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
