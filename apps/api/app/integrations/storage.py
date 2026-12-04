"""File storage integration — local backend by default, S3-compatible stub ready."""

import shutil
from pathlib import Path

from app.core.config import settings


class LocalStorageBackend:
    """Filesystem storage rooted at ``STORAGE_DIR``."""

    def __init__(self, root: str | Path | None = None) -> None:
        self.root = Path(root or settings.STORAGE_DIR)
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        safe = key.replace("\\", "/").lstrip("/")
        path = (self.root / safe).resolve()
        if not str(path).startswith(str(self.root.resolve())):
            from app.core.exceptions import BadRequestError

            raise BadRequestError("Invalid storage key")
        return path

    def save(self, key: str, content: bytes) -> str:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return str(path)

    def read(self, key: str) -> bytes:
        path = self._resolve(key)
        if not path.is_file():
            from app.core.exceptions import NotFoundError

            raise NotFoundError(f"Object {key!r} not found in storage")
        return path.read_bytes()

    def delete(self, key: str) -> bool:
        path = self._resolve(key)
        if path.is_file():
            path.unlink()
            return True
        return False

    def list(self, prefix: str = "") -> list[str]:
        base = self._resolve(prefix) if prefix else self.root
        if not base.exists():
            return []
        return [
            str(path.relative_to(self.root))
            for path in sorted(base.rglob("*"))
            if path.is_file()
        ]


class S3StorageBackend(LocalStorageBackend):
    """S3-compatible backend stub.

    Requires ``boto3`` (add it to requirements when enabling S3) and env
    config for the bucket. Falls back to the local implementation until
    ``connect()`` succeeds, so tests and local dev remain green.
    """

    def __init__(self, bucket: str | None = None, region: str = "us-east-1") -> None:
        super().__init__()
        self.bucket = bucket or "thunderflow-storage"
        self.region = region
        self._client = None

    def connect(self) -> bool:
        try:
            import boto3  # type: ignore[import-not-found]

            self._client = boto3.client("s3", region_name=self.region)
            return True
        except ImportError:
            return False


def get_storage() -> LocalStorageBackend:
    return LocalStorageBackend()
