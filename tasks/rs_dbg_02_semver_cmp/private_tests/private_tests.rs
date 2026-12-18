use rs_dbg_02_semver_cmp::SemVer;

#[test]
fn test_semver_precedence_and_build_equality() {
    let v1 = SemVer::parse("1.0.0-alpha.2+build.1").unwrap();
    let v2 = SemVer::parse("1.0.0-alpha.10+build.99").unwrap();
    let v3 = SemVer::parse("1.0.0-alpha.beta").unwrap();
    let v4 = SemVer::parse("1.0.0").unwrap();
    assert!(v1 < v2);
    assert!(v2 < v3);
    assert!(v3 < v4);

    let b1 = SemVer::parse("2.1.0+exp.sha1").unwrap();
    let b2 = SemVer::parse("2.1.0+exp.sha2").unwrap();
    assert_eq!(b1, b2);
    assert_eq!(b1.cmp(&b2), std::cmp::Ordering::Equal);
    assert_eq!(b1.build.as_deref(), Some("exp.sha1"));
}

#[test]
fn test_semver_leading_zeros_and_empty_rejected() {
    assert!(SemVer::parse("01.0.0").is_err());
    assert!(SemVer::parse("1.02.0").is_err());
    assert!(SemVer::parse("1.0.0-01").is_err());
    assert!(SemVer::parse("1.0.0-").is_err());
    assert!(SemVer::parse("1.0.0+").is_err());
    assert!(SemVer::parse("1.0.0-alpha..1").is_err());
    assert!(SemVer::parse("0.0.0-0").is_ok());
}
