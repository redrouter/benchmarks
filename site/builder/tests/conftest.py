import pytest


@pytest.fixture(scope="session")
def site_input(tmp_path_factory):
    from site_data import site_data

    return site_data(tmp_path_factory.getbasetemp() / "site-input")
