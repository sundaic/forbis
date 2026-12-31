import hashlib
import hmac

from cryptography.fernet import Fernet, MultiFernet

from app.core.config import Settings


def _fernet(settings: Settings) -> MultiFernet:
    keys = settings.data_encryption_keys.get_secret_value().split(",")
    return MultiFernet([Fernet(key.strip()) for key in keys if key.strip()])


def encrypt(settings: Settings, data: bytes) -> bytes:
    return _fernet(settings).encrypt(data)


def decrypt(settings: Settings, token: bytes) -> bytes:
    return _fernet(settings).decrypt(token)


def rotate(settings: Settings, token: bytes) -> bytes:
    """Re-encrypts with the first configured key."""
    return _fernet(settings).rotate(token)


def encrypt_text(settings: Settings, value: str) -> str:
    return encrypt(settings, value.encode()).decode()


def decrypt_text(settings: Settings, value: str) -> str:
    return decrypt(settings, value.encode()).decode()


def hmac_hex(key: str, value: str) -> str:
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).hexdigest()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
