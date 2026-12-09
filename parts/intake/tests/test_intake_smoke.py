import claims_intake


def test_package_exposes_version() -> None:
    assert claims_intake.__version__ == "0.1.0"
