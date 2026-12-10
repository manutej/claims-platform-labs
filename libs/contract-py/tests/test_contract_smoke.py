import claims_contract


def test_package_exposes_version() -> None:
    assert claims_contract.__version__ == "0.1.0"
