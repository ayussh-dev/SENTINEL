"""
Unit Tests for Authentication Module
"""
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.core.security import (
    hash_password,
    verify_password,
    needs_rehash,
    create_access_token,
    create_refresh_token,
    create_token_pair,
    decode_token,
    TokenData,
    TokenPair,
)
from app.models.user import User, UserRole


class TestPasswordHashing:
    """Tests for Argon2id password hashing."""

    def test_hash_password_returns_string(self):
        """Hash should return a string."""
        hashed = hash_password("testpassword123")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_hash_password_different_each_time(self):
        """Same password should produce different hashes (salt)."""
        hash1 = hash_password("testpassword123")
        hash2 = hash_password("testpassword123")
        assert hash1 != hash2

    def test_verify_password_correct(self):
        """Correct password should verify."""
        password = "testpassword123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Incorrect password should not verify."""
        hashed = hash_password("correctpassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_verify_password_empty_string(self):
        """Empty password should not verify."""
        hashed = hash_password("somepassword")
        assert verify_password("", hashed) is False

    def test_needs_rehash_false_for_current_hash(self):
        """Current hash should not need rehash."""
        hashed = hash_password("testpassword123")
        assert needs_rehash(hashed) is False


class TestJWTTokenCreation:
    """Tests for JWT token creation and validation."""

    def test_create_access_token(self):
        """Access token should be created with correct payload."""
        user_id = str(uuid4())
        email = "test@example.com"
        role = "analyst"

        token = create_access_token(user_id, email, role)

        assert isinstance(token, str)
        assert len(token) > 0

        # Decode and verify
        decoded = decode_token(token)
        assert decoded.sub == user_id
        assert decoded.email == email
        assert decoded.role == role
        assert decoded.type == "access"

    def test_create_refresh_token(self):
        """Refresh token should be created with correct payload."""
        user_id = str(uuid4())
        email = "test@example.com"
        role = "analyst"

        token = create_refresh_token(user_id, email, role)

        assert isinstance(token, str)
        assert len(token) > 0

        decoded = decode_token(token)
        assert decoded.sub == user_id
        assert decoded.email == email
        assert decoded.role == role
        assert decoded.type == "refresh"

    def test_create_token_pair(self):
        """Token pair should contain both access and refresh tokens."""
        user = User(
            id=uuid4(),
            email="test@example.com",
            full_name="Test User",
            password_hash=hash_password("password123"),
            role=UserRole.ANALYST,
        )

        pair = create_token_pair(user)

        assert isinstance(pair, TokenPair)
        assert pair.access_token != pair.refresh_token
        assert pair.token_type == "bearer"
        assert pair.expires_in > 0

        # Verify both tokens
        access_decoded = decode_token(pair.access_token)
        refresh_decoded = decode_token(pair.refresh_token)

        assert access_decoded.type == "access"
        assert refresh_decoded.type == "refresh"
        assert access_decoded.sub == str(user.id)
        assert refresh_decoded.sub == str(user.id)

    def test_token_expiry_times(self):
        """Tokens should have correct expiry times."""
        from app.core.config import settings

        user_id = str(uuid4())
        access_token = create_access_token(user_id, "test@test.com", "analyst")
        refresh_token = create_refresh_token(user_id, "test@test.com", "analyst")

        access_decoded = decode_token(access_token)
        refresh_decoded = decode_token(refresh_token)

        now = datetime.now(timezone.utc)
        access_expiry = datetime.fromtimestamp(access_decoded.exp, tz=timezone.utc)
        refresh_expiry = datetime.fromtimestamp(refresh_decoded.exp, tz=timezone.utc)

        # Access token: ~15 minutes
        assert (access_expiry - now) < timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES + 1)
        assert (access_expiry - now) > timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES - 1)

        # Refresh token: ~7 days
        assert (refresh_expiry - now) < timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS + 1)
        assert (refresh_expiry - now) > timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS - 1)

    def test_decode_token_invalid_signature(self):
        """Invalid signature should raise exception."""
        # Create a token with different secret
        import jwt
        payload = {
            "sub": str(uuid4()),
            "email": "test@test.com",
            "role": "analyst",
            "type": "access",
            "jti": str(uuid4()),
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=15)).timestamp()),
            "iat": int(datetime.now(timezone.utc).timestamp()),
        }
        fake_token = jwt.encode(payload, "wrong-secret", algorithm="HS256")

        with pytest.raises(Exception):
            decode_token(fake_token)

    def test_decode_token_expired(self):
        """Expired token should raise exception."""
        import jwt
        from app.core.config import settings

        payload = {
            "sub": str(uuid4()),
            "email": "test@test.com",
            "role": "analyst",
            "type": "access",
            "jti": str(uuid4()),
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=1)).timestamp()),
            "iat": int((datetime.now(timezone.utc) - timedelta(minutes=16)).timestamp()),
        }
        expired_token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

        with pytest.raises(Exception):
            decode_token(expired_token)

    def test_decode_token_wrong_type(self):
        """Refresh token used as access should fail validation logic."""
        user = User(
            id=uuid4(),
            email="test@example.com",
            full_name="Test User",
            password_hash=hash_password("password123"),
            role=UserRole.ANALYST,
        )
        pair = create_token_pair(user)

        # Try to use refresh token where access expected
        refresh_decoded = decode_token(pair.refresh_token)
        assert refresh_decoded.type == "refresh"

        # The actual endpoint validation would check token_data.type == "access"
        assert refresh_decoded.type != "access"


class TestTokenDataModel:
    """Tests for TokenData Pydantic model."""

    def test_token_data_creation(self):
        """TokenData should be created with all fields."""
        token_data = TokenData(
            sub=str(uuid4()),
            email="test@test.com",
            role="analyst",
            type="access",
            jti=str(uuid4()),
            exp=int((datetime.now(timezone.utc) + timedelta(minutes=15)).timestamp()),
            iat=int(datetime.now(timezone.utc).timestamp()),
        )

        assert token_data.sub is not None
        assert token_data.email == "test@test.com"
        assert token_data.role == "analyst"
        assert token_data.type == "access"
        assert token_data.jti is not None
        assert token_data.exp > token_data.iat


class TestPasswordEdgeCases:
    """Tests for edge cases in password handling."""

    def test_very_long_password(self):
        """Very long password should work."""
        long_password = "a" * 1000
        hashed = hash_password(long_password)
        assert verify_password(long_password, hashed) is True

    def test_unicode_password(self):
        """Unicode password should work."""
        unicode_password = "pässwörd🔐测试"
        hashed = hash_password(unicode_password)
        assert verify_password(unicode_password, hashed) is True

    def test_special_characters_password(self):
        """Password with special characters should work."""
        special_password = "!@#$%^&*()_+-=[]{}|;':\",./<>?"
        hashed = hash_password(special_password)
        assert verify_password(special_password, hashed) is True

    def test_empty_password_fails(self):
        """Empty password should fail verification."""
        hashed = hash_password("somepassword")
        assert verify_password("", hashed) is False


@pytest.mark.asyncio
class TestRefreshTokenStorage:
    """Tests for refresh token Redis storage (mocked)."""

    @patch("redis.asyncio.from_url")
    async def test_store_refresh_token(self, mock_from_url):
        """Store refresh token should call Redis hset and expire."""
        mock_client = AsyncMock()
        mock_from_url.return_value = mock_client

        from app.core.security import store_refresh_token
        from app.core.config import settings

        await store_refresh_token(
            user_id="test-user-id",
            refresh_token="test-token",
            user_agent="test-agent",
            ip_address="127.0.0.1",
        )

        mock_from_url.assert_called_once_with(settings.CELERY_BROKER_URL)
        mock_client.hset.assert_called_once()
        mock_client.expire.assert_called_once()
        mock_client.close.assert_called_once()

    @patch("redis.asyncio.from_url")
    async def test_verify_refresh_token_exists(self, mock_from_url):
        """Verify refresh token should return user_id if exists."""
        mock_client = AsyncMock()
        mock_client.hget.return_value = "test-user-id"
        mock_from_url.return_value = mock_client

        from app.core.security import verify_refresh_token

        result = await verify_refresh_token("test-token")

        assert result == "test-user-id"
        mock_client.hget.assert_called_once()
        mock_client.close.assert_called_once()

    @patch("redis.asyncio.from_url")
    async def test_verify_refresh_token_not_exists(self, mock_from_url):
        """Verify refresh token should return None if not exists."""
        mock_client = AsyncMock()
        mock_client.hget.return_value = None
        mock_from_url.return_value = mock_client

        from app.core.security import verify_refresh_token

        result = await verify_refresh_token("test-token")

        assert result is None
        mock_client.hget.assert_called_once()
        mock_client.close.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])