use rs_dbg_02_semver_cmp::SemVer;

#[test]
fn test_basic_parse() {
    let a = SemVer::parse("1.2.3").unwrap();
    let b = SemVer::parse("1.3.0").unwrap();
    assert!(a < b);
}
