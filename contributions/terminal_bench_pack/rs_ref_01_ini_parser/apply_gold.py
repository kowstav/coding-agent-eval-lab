import pathlib, sys
GOLD = '''use std::collections::HashMap;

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

fn strip_unquoted_comment(raw: &str) -> &str {
    for (idx, ch) in raw.char_indices() {
        if ch == '#' || ch == ';' {
            return &raw[..idx];
        }
    }
    raw
}

fn parse_value(raw: &str, line_no: usize) -> Result<String, ParseError> {
    let trimmed = raw.trim_start();
    if let Some(rest) = trimmed.strip_prefix('"') {
        let mut out = String::new();
        let mut chars = rest.char_indices();
        let mut closed = false;
        let mut tail_idx = rest.len();
        while let Some((i, ch)) = chars.next() {
            if ch == '\\\\' {
                match chars.next() {
                    Some((_, 'n')) => out.push('\\n'),
                    Some((_, '"')) => out.push('"'),
                    Some((_, '\\\\')) => out.push('\\\\'),
                    Some((_, other)) => out.push(other),
                    None => return Err(ParseError { line: line_no, message: "dangling escape".into() }),
                }
            } else if ch == '"' {
                closed = true;
                tail_idx = i + 1;
                break;
            } else {
                out.push(ch);
            }
        }
        if !closed {
            return Err(ParseError { line: line_no, message: "unterminated string literal".into() });
        }
        let trailing = strip_unquoted_comment(&rest[tail_idx..]).trim();
        if !trailing.is_empty() {
            return Err(ParseError { line: line_no, message: "unexpected trailing tokens after quoted value".into() });
        }
        Ok(out)
    } else {
        Ok(strip_unquoted_comment(trimmed).trim().to_string())
    }
}

pub fn parse_ini(input: &str) -> Result<IniDoc, ParseError> {
    let mut doc = IniDoc::default();
    let mut cur = String::new();
    for (idx, raw_line) in input.lines().enumerate() {
        let line_no = idx + 1;
        let trimmed = raw_line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') || trimmed.starts_with(';') {
            continue;
        }
        if trimmed.starts_with('[') {
            let no_comment = strip_unquoted_comment(trimmed).trim();
            if !no_comment.ends_with(']') || no_comment.len() < 2 {
                return Err(ParseError { line: line_no, message: "unclosed section header".into() });
            }
            let sec = no_comment[1..no_comment.len() - 1].trim();
            if sec.is_empty() {
                return Err(ParseError { line: line_no, message: "empty section name".into() });
            }
            cur = sec.to_string();
            doc.sections.entry(cur.clone()).or_default();
        } else {
            let (raw_k, raw_v) = trimmed.split_once('=').ok_or_else(|| ParseError {
                line: line_no,
                message: "missing `=` in assignment".into(),
            })?;
            let key = raw_k.trim();
            if key.is_empty() {
                return Err(ParseError { line: line_no, message: "empty key".into() });
            }
            let val = parse_value(raw_v, line_no)?;
            doc.sections.entry(cur.clone()).or_default().insert(key.to_string(), val);
        }
    }
    Ok(doc)
}
'''
pathlib.Path(sys.argv[1], "src", "lib.rs").write_text(GOLD, encoding="utf-8")
