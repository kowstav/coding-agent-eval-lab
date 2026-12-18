use rs_ref_01_ini_parser::parse_ini;

#[test]
fn test_ini_basic() {
    let doc = parse_ini("[db]\nhost = localhost\nport = 5432\n").unwrap();
    assert_eq!(doc.get("db", "host"), Some("localhost"));
}
