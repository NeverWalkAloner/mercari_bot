import pytest

from mercari_bot.config import Settings


@pytest.fixture
def settings(monkeypatch) -> Settings:
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("MERCARI_BASE_URL", "https://jp.mercari.com/search")
    monkeypatch.setenv("REQUEST_TIMEOUT_SECONDS", "5")
    # _env_file=None: rely only on the env vars above, not a real .env file.
    return Settings(_env_file=None)
