use std::collections::HashMap;

#[derive(Debug, Clone, Eq, PartialEq)]
pub struct ParseError {
    pub line: usize,
    pub message: String,
}

#[derive(Debug, Clone, Eq, PartialEq, Default)]
pub struct IniDoc {
    pub sections: HashMap<String, HashMap<String, String>>,
}

impl IniDoc {
    pub fn get(&self, section: &str, key: &str) -> Option<&str> {
        self.sections.get(section).and_then(|m| m.get(key)).map(|s| s.as_str())
    }
}

pub fn parse_ini(input: &str) -> Result<IniDoc, ParseError> {
    let mut doc = IniDoc::default();
    let mut cur = String::new();
    for line in input.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        if trimmed.starts_with('[') {
            cur = trimmed[1..trimmed.len() - 1].to_string();
        } else {
            let (k, v) = trimmed.split_once('=').unwrap();
            doc.sections.entry(cur.clone()).or_default().insert(k.trim().to_string(), v.trim().to_string());
        }
    }
    Ok(doc)
}
