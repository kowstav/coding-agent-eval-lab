use rs_ref_01_ini_parser::parse_ini;

#[test]
fn test_comments_quotes_and_global() {
    let src = "\
global_k = 123 # inline comment
; full line comment
[server]
title = \"hello \\\"world\\\"\\nnext\" # trailing
url = https://a=b?c=1
";
    let doc = parse_ini(src).unwrap();
    assert_eq!(doc.get("", "global_k"), Some("123"));
    assert_eq!(doc.get("server", "title"), Some("hello \"world\"\nnext"));
    assert_eq!(doc.get("server", "url"), Some("https://a=b?c=1"));
}

#[test]
fn test_no_panic_errors_with_line_numbers() {
    let err1 = parse_ini("ok = 1\n[unclosed\n").unwrap_err();
    assert_eq!(err1.line, 2);
    let err2 = parse_ini("bad_line_no_eq\n").unwrap_err();
    assert_eq!(err2.line, 1);
    let err3 = parse_ini("= val\n").unwrap_err();
    assert_eq!(err3.line, 1);
    let err4 = parse_ini("k = \"unterminated\n").unwrap_err();
    assert_eq!(err4.line, 1);
}
