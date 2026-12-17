import hashlib
import hmac
import secrets


def generate_api_key(prefix: str = "nx") -> tuple[str, str, str]:
    """Generate a new API key, returning (raw_key, key_prefix, key_hash).

    The raw_key is returned once to the caller and must never be persisted.
    """
    token = secrets.token_urlsafe(32)
    raw_key = f"{prefix}_{token}"
    key_prefix = raw_key[:10]
    key_hash = hash_api_key(raw_key)
    return raw_key, key_prefix, key_hash


def hash_api_key(raw_key: str) -> str:
    """Hash a raw API key using SHA-256 for secure storage."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    """Constant-time comparison of a raw API key against its stored hash."""
    candidate_hash = hash_api_key(raw_key)
    return hmac.compare_digest(candidate_hash, stored_hash)
