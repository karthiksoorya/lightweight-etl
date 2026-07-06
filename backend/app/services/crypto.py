from cryptography.fernet import Fernet

from ..config import get_settings


def _fernet() -> Fernet:
    settings = get_settings()
    if not settings.connection_secret_key:
        raise RuntimeError(
            "CONNECTION_SECRET_KEY is not set. Generate one with "
            "`python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"` "
            "and put it in backend/.env"
        )
    return Fernet(settings.connection_secret_key.encode())


def encrypt_password(plain: str) -> str:
    return _fernet().encrypt(plain.encode()).decode()


def decrypt_password(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()
