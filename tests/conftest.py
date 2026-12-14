"""Never charge real AI budgets or open the deployment database during tests."""
import pytest


@pytest.fixture(autouse=True)
def isolated_ai_storage(tmp_path, monkeypatch):
    for key in ("FIGURECHECK_AI_LIMIT_DATABASE_URL", "FIGURECHECK_AI_LIMIT_PASSWORD", "RENDER"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.delenv("FIGURECHECK_REQUIRE_SHARED_AI_LIMITS", raising=False)
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_DB", str(tmp_path / "test-allowances.db"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
