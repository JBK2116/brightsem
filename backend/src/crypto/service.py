import base64
import hashlib

import bcrypt


class CryptoService:
    def __init__(self) -> None:
        pass

    def hash_password(self, password: str) -> str:
        """
        Hashes a password using the bcrypt-sha256 scheme.

        Pre-hashes the password with SHA-256 and base64-encodes the digest
        before bcrypt so that passwords longer than bcrypt's 72-byte limit
        are handled without truncation.

        Args:
            password: The plaintext password to hash.

        Returns:
            The full bcrypt hash string (version, cost, salt, and hash).

        Raises:
            ValueError: If password is empty.
        """
        if not password:
            raise ValueError("password must be provided for hashing")
        hashed = bcrypt.hashpw(
            base64.b64encode(hashlib.sha256(password.encode("utf-8")).digest()), bcrypt.gensalt()
        )
        return hashed.decode("utf-8")

    def check_password(self, raw_password: str, hashed_password: str) -> bool:
        """
        Verifies a plaintext password against a stored bcrypt hash.

        Applies the same SHA-256 + base64 pre-hash used by
        :meth:`hash_password` before checking, so the transform matches on
        both save and verify.

        Args:
            raw_password: The plaintext password to verify.
            hashed_password: The stored bcrypt hash string to compare against.

        Returns:
            True if the password matches the hash, False otherwise.

        Raises:
            ValueError: If raw_password or hashed_password is empty.
        """
        if not raw_password or not hashed_password:
            raise ValueError("raw_password and hashed_password must be provided for verification")
        candidate = base64.b64encode(hashlib.sha256(raw_password.encode("utf-8")).digest())
        return bcrypt.checkpw(candidate, hashed_password.encode("utf-8"))
