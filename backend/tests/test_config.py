import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import generate_api_key, verify_api_key


def test_default_settings():
    settings = Settings()
    assert settings.app_name == "NEXUS"
    assert settings.debug is False
    assert settings.environment == "development"


def test_production_disallows_debug():
    with pytest.raises(ValidationError, match="debug must be False"):
        Settings(environment="production", debug=True)


def test_cors_origins_csv_parsing():
    settings = Settings(cors_origins="https://a.example.com, https://b.example.com")
    assert settings.cors_origins == ["https://a.example.com", "https://b.example.com"]


def test_api_key_hashing_and_verification():
    raw_key, key_prefix, key_hash = generate_api_key()
    assert raw_key.startswith(key_prefix)
    assert raw_key != key_hash
    assert verify_api_key(raw_key, key_hash) is True
    assert verify_api_key("nx_invalid_key", key_hash) is False
