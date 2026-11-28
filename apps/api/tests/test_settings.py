import pytest
from pydantic import ValidationError

from railspot_api.settings import Settings


def test_defaults_describe_a_local_development_process() -> None:
    settings = Settings()

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.release_version == "unreleased"
    assert settings.api_docs_enabled


def test_values_are_read_from_prefixed_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAILSPOT_ENVIRONMENT", "production")
    monkeypatch.setenv("RAILSPOT_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("RAILSPOT_RELEASE_VERSION", "0.0.1")

    settings = Settings()

    assert settings.environment == "production"
    assert settings.log_level == "WARNING"
    assert settings.release_version == "0.0.1"
    assert not settings.api_docs_enabled


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("RAILSPOT_ENVIRONMENT", "prod"),
        ("RAILSPOT_LOG_LEVEL", "VERBOSE"),
        ("RAILSPOT_RELEASE_VERSION", ""),
        ("RAILSPOT_RELEASE_VERSION", "1.0.0\nforged log line"),
        ("RAILSPOT_RELEASE_VERSION", "<script>"),
    ],
)
def test_invalid_values_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError):
        Settings()


def test_settings_are_immutable() -> None:
    settings = Settings()

    with pytest.raises(ValidationError):
        settings.environment = "production"  # type: ignore[misc]  # Verifies runtime immutability.
