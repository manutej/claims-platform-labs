import claims_audit


def test_package_exposes_version() -> None:
    assert claims_audit.__version__ == "0.1.0"
