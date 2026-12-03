from app.core.config import Settings


def test_sample_ai_keys_are_treated_as_unconfigured():
    settings = Settings(
        _env_file=None,
        OPENAI_API_KEY="sk-your-openai-api-key",
        GEMINI_API_KEY="your-gemini-api-key",
    )

    assert settings.OPENAI_API_KEY is None
    assert settings.GEMINI_API_KEY is None


def test_test_ai_keys_are_treated_as_unconfigured():
    settings = Settings(
        _env_file=None,
        OPENAI_API_KEY="test-openai-key",
        GEMINI_API_KEY="test-gemini-key",
    )

    assert settings.OPENAI_API_KEY is None
    assert settings.GEMINI_API_KEY is None


def test_real_ai_keys_are_preserved():
    settings = Settings(_env_file=None, OPENAI_API_KEY="sk-live-key")

    assert settings.OPENAI_API_KEY == "sk-live-key"
