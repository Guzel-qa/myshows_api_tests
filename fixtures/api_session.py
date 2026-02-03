import pytest
from helpers.allure_report import ApiSession


@pytest.fixture(scope="session")
def api_session():
    session = ApiSession()
    yield session
