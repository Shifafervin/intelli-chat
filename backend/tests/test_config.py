import pytest
from pydantic import ValidationError
from app.core.config import Settings


def test_valid_sampling_parameters():
    config = Settings(
        _env_file=None,
        SECRET_KEY="test-secret-key-with-more-than-32-characters",
        GEMINI_TEMPERATURE=0.7,
        GEMINI_TOP_P=0.95,
        GEMINI_TOP_K=40,
        GEMINI_SEED=42,
    )

    assert config.GEMINI_TEMPERATURE == 0.7
    assert config.GEMINI_TOP_P == 0.95
    assert config.GEMINI_TOP_K == 40
    assert config.GEMINI_SEED == 42


@pytest.mark.parametrize(
    "parameter,value",
    [
        ("GEMINI_TEMPERATURE", -0.1),
        ("GEMINI_TEMPERATURE", 2.1),
        ("GEMINI_TOP_P", 0),
        ("GEMINI_TOP_P", 1.1),
        ("GEMINI_TOP_K", 0),
    ],
)
def test_invalid_sampling_parameters(parameter, value):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="test-secret-key-with-more-than-32-characters",
            **{parameter: value},
        )