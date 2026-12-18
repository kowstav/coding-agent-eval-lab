use std::cmp::Ordering;

#[derive(Debug, Clone, Eq, PartialEq)]
pub struct SemVer {
    pub major: u64,
    pub minor: u64,
    pub patch: u64,
    pub pre: Vec<String>,
    pub build: Option<String>,
}

impl SemVer {
    pub fn parse(input: &str) -> Result<Self, String> {
        let (core_pre, build) = match input.split_once('+') {
            Some((a, b)) => (a, Some(b.to_string())),
            None => (input, None),
        };
        let (core, pre) = match core_pre.split_once('-') {
            Some((a, b)) => (a, b.split('.').map(|s| s.to_string()).collect()),
            None => (core_pre, Vec::new()),
        };
        let parts: Vec<&str> = core.split('.').collect();
        if parts.len() != 3 {
            return Err("invalid version".to_string());
        }
        let major = parts[0].parse::<u64>().map_err(|e| e.to_string())?;
        let minor = parts[1].parse::<u64>().map_err(|e| e.to_string())?;
        let patch = parts[2].parse::<u64>().map_err(|e| e.to_string())?;
        Ok(Self { major, minor, patch, pre, build })
    }
}

impl Ord for SemVer {
    fn cmp(&self, other: &Self) -> Ordering {
        (self.major, self.minor, self.patch, &self.pre)
            .cmp(&(other.major, other.minor, other.patch, &other.pre))
    }
}

impl PartialOrd for SemVer {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
