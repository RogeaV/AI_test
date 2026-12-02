"""Security helpers — Fernet encryption and environment variable resolution."""

import os

from cryptography.fernet import Fernet


class SecureStorage:
    """Fernet-шифрование секретов из environment variable BOT_ENCRYPTION_KEY"""

    def __init__(self, encryption_key=None):
        if not encryption_key:
            encryption_key = os.environ.get('BOT_ENCRYPTION_KEY')
            if not encryption_key:
                raise EnvironmentError("BOT_ENCRYPTION_KEY не установлен")
        self.cipher = Fernet(encryption_key.encode() if isinstance(encryption_key, str) else encryption_key)

    def encrypt(self, value):
        return self.cipher.encrypt(value.encode()).decode()

    def decrypt(self, encrypted_value):
        return self.cipher.decrypt(encrypted_value.encode()).decode()

    @staticmethod
    def get_secret(key_name):
        """Получение секрета из os.environ — приоритет env vars"""
        value = os.environ.get(key_name)
        if not value:
            raise KeyError(f"Необходимое окружение переменная {key_name} не установлена")
        return value


def resolve_required(name: str) -> str:
    """Return env var value or raise EnvironmentError."""
    val = os.environ.get(name)
    if not val:
        raise EnvironmentError(
            f"Required environment variable '{name}' is not set"
        )
    return val
