"""
Pytest fixtures pro MiniBank FE testy. Nezávisí na pytest-playwright pluginu —
používá přímo playwright.sync_api. Stačí mít `playwright` Python balíček (je
nainstalovaný systémově) a stažený Chromium (`playwright install chromium`).
"""
import os
import pytest
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.environ.get("FE_BASE_URL", "http://localhost:4001")


@pytest.fixture(scope="session")
def api_token() -> str:
    return os.environ.get("API_TOKEN", "dev-token")


@pytest.fixture(scope="session")
def _playwright():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(_playwright) -> Browser:
    headless = os.environ.get("HEADED", "0") != "1"
    b = _playwright.chromium.launch(headless=headless)
    yield b
    b.close()


@pytest.fixture
def context(browser: Browser) -> BrowserContext:
    ctx = browser.new_context()
    yield ctx
    ctx.close()


@pytest.fixture
def page(context: BrowserContext) -> Page:
    return context.new_page()


@pytest.fixture
def logged_in_page(page: Page, base_url: str, api_token: str) -> Page:
    """Stránka s vyplněným tokenem a aktivním session (po loginu)."""
    page.goto(base_url)
    page.get_by_test_id("token-input").fill(api_token)
    page.get_by_test_id("login-btn").click()
    page.wait_for_selector('[data-testid="view-accounts"]:not([hidden])')
    return page
