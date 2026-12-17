import uuid
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from app.core.database import get_session_factory
from app.core.security import generate_api_key, hash_api_key, verify_api_key
from app.models.api_key import APIKey
from app.schemas.keys import APIKeyCreateRequest, APIKeyCreateResponse, APIKeyInfo

# In-memory store used only when DATABASE_URL is not configured
_in_memory_keys: dict[UUID, dict] = {}


def _to_info(row: dict | APIKey) -> APIKeyInfo:
    if isinstance(row, dict):
        return APIKeyInfo(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            key_prefix=row["key_prefix"],
            is_active=row["is_active"],
            rate_limit_rpm=row["rate_limit_rpm"],
            daily_quota=row["daily_quota"],
            expires_at=row["expires_at"],
            revoked_at=row["revoked_at"],
            last_used_at=row["last_used_at"],
            created_at=row["created_at"],
        )
    return APIKeyInfo(
        id=row.id,
        name=row.name,
        description=row.description,
        key_prefix=row.key_prefix,
        is_active=row.is_active,
        rate_limit_rpm=row.rate_limit_rpm,
        daily_quota=row.daily_quota,
        expires_at=row.expires_at,
        revoked_at=row.revoked_at,
        last_used_at=row.last_used_at,
        created_at=row.created_at,
    )


async def create_api_key(req: APIKeyCreateRequest) -> APIKeyCreateResponse:
    """Generate a new API key, persist only its hash, and return raw_key once."""
    raw_key, key_prefix, key_hash = generate_api_key()
    now = datetime.now(UTC)

    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            row = APIKey(
                name=req.name,
                description=req.description,
                key_prefix=key_prefix,
                key_hash=key_hash,
                is_active=True,
                rate_limit_rpm=req.rate_limit_rpm,
                daily_quota=req.daily_quota,
                expires_at=req.expires_at,
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            info = _to_info(row)
            return APIKeyCreateResponse(**info.model_dump(), raw_key=raw_key)

    key_id = uuid.uuid4()
    record = {
        "id": key_id,
        "name": req.name,
        "description": req.description,
        "key_prefix": key_prefix,
        "key_hash": key_hash,
        "is_active": True,
        "rate_limit_rpm": req.rate_limit_rpm,
        "daily_quota": req.daily_quota,
        "expires_at": req.expires_at,
        "revoked_at": None,
        "last_used_at": None,
        "created_at": now,
    }
    _in_memory_keys[key_id] = record
    info = _to_info(record)
    return APIKeyCreateResponse(**info.model_dump(), raw_key=raw_key)


async def list_api_keys() -> list[APIKeyInfo]:
    """List all API keys (metadata only, never hashes or raw keys)."""
    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(APIKey).order_by(APIKey.created_at.desc())
            result = await session.execute(stmt)
            return [_to_info(r) for r in result.scalars().all()]

    return [_to_info(r) for r in reversed(list(_in_memory_keys.values()))]


async def revoke_api_key(key_id: UUID) -> APIKeyInfo | None:
    """Revoke an API key by ID."""
    now = datetime.now(UTC)
    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(APIKey).where(APIKey.id == key_id)
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            if row is None:
                return None
            row.is_active = False
            row.revoked_at = now
            await session.commit()
            await session.refresh(row)
            return _to_info(row)

    record = _in_memory_keys.get(key_id)
    if record is None:
        return None
    record["is_active"] = False
    record["revoked_at"] = now
    return _to_info(record)


async def authenticate_api_key(raw_key: str) -> APIKeyInfo | None:
    """Validate a raw API key using constant-time hash comparison."""
    candidate_hash = hash_api_key(raw_key)
    now = datetime.now(UTC)

    factory = get_session_factory()
    if factory is not None:
        async with factory() as session:
            stmt = select(APIKey).where(APIKey.key_hash == candidate_hash)
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            if row is None or not verify_api_key(raw_key, row.key_hash):
                return None
            if not row.is_active or row.revoked_at is not None:
                return None
            if row.expires_at is not None and row.expires_at <= now:
                return None
            row.last_used_at = now
            await session.commit()
            await session.refresh(row)
            return _to_info(row)

    for record in _in_memory_keys.values():
        if verify_api_key(raw_key, record["key_hash"]):
            if not record["is_active"] or record["revoked_at"] is not None:
                return None
            if record["expires_at"] is not None and record["expires_at"] <= now:
                return None
            record["last_used_at"] = now
            return _to_info(record)
    return None
