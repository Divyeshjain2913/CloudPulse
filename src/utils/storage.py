"""Storage adapter interface plus local filesystem and GCS implementations."""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

from config.settings import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class StorageAdapter(ABC):
    """Abstract storage interface so local and GCS backends are interchangeable."""

    @abstractmethod
    def upload_file(self, local_path: Path | str, remote_path: str) -> str:
        """Store a local file at the target logical path and return its URI."""

    @abstractmethod
    def download_file(self, remote_path: str, local_path: Path | str) -> Path:
        """Download a stored file to a local destination path."""

    @abstractmethod
    def list_files(self, prefix: str = "") -> List[str]:
        """List stored file paths matching a prefix."""

    @abstractmethod
    def exists(self, remote_path: str) -> bool:
        """Check whether a file exists in storage."""


class LocalStorageAdapter(StorageAdapter):
    """Local filesystem storage adapter mirroring the GCS bucket prefix layout."""

    def __init__(self, base_dir: Path | None = None) -> None:
        settings = get_settings()
        self.base_dir = Path(base_dir) if base_dir else settings.data_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve(self, remote_path: str) -> Path:
        cleaned = remote_path.lstrip("/").replace("\\", "/")
        return self.base_dir / cleaned

    def upload_file(self, local_path: Path | str, remote_path: str) -> str:
        src = Path(local_path)
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {src}")
        dst = self._resolve(remote_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        logger.info("LocalStorage uploaded %s -> %s", src.name, dst)
        return str(dst)

    def download_file(self, remote_path: str, local_path: Path | str) -> Path:
        src = self._resolve(remote_path)
        if not src.exists():
            raise FileNotFoundError(f"Stored file not found: {src}")
        dst = Path(local_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        logger.info("LocalStorage downloaded %s -> %s", src, dst)
        return dst

    def list_files(self, prefix: str = "") -> List[str]:
        target = self._resolve(prefix) if prefix else self.base_dir
        if not target.exists():
            return []
        return sorted(
            str(p.relative_to(self.base_dir)).replace("\\", "/")
            for p in target.rglob("*")
            if p.is_file()
        )

    def exists(self, remote_path: str) -> bool:
        return self._resolve(remote_path).exists()


class GCSStorageAdapter(StorageAdapter):
    """Google Cloud Storage adapter using Application Default Credentials (ADC).

    Does NOT create buckets automatically so no unexpected billing charges occur.
    """

    def __init__(
        self,
        bucket_name: str | None = None,
        project_id: str | None = None,
    ) -> None:
        settings = get_settings()
        self.bucket_name = bucket_name or settings.gcs_bucket_name
        self.project_id = project_id or settings.gcp_project_id
        self._client = None
        self._bucket = None

    def _get_bucket(self):
        if self._bucket is None:
            from google.cloud import storage

            self._client = storage.Client(project=self.project_id)
            self._bucket = self._client.bucket(self.bucket_name)
        return self._bucket

    def upload_file(self, local_path: Path | str, remote_path: str) -> str:
        src = Path(local_path)
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {src}")
        bucket = self._get_bucket()
        blob_name = remote_path.lstrip("/")
        blob = bucket.blob(blob_name)
        blob.upload_from_filename(str(src))
        uri = f"gs://{self.bucket_name}/{blob_name}"
        logger.info("GCS uploaded %s -> %s", src.name, uri)
        return uri

    def download_file(self, remote_path: str, local_path: Path | str) -> Path:
        bucket = self._get_bucket()
        blob_name = remote_path.lstrip("/")
        blob = bucket.blob(blob_name)
        dst = Path(local_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(dst))
        logger.info("GCS downloaded gs://%s/%s -> %s", self.bucket_name, blob_name, dst)
        return dst

    def list_files(self, prefix: str = "") -> List[str]:
        bucket = self._get_bucket()
        blobs = self._client.list_blobs(bucket, prefix=prefix.lstrip("/"))
        return sorted(blob.name for blob in blobs)

    def exists(self, remote_path: str) -> bool:
        bucket = self._get_bucket()
        return bucket.blob(remote_path.lstrip("/")).exists()


def get_storage_adapter(mode: str | None = None) -> StorageAdapter:
    """Factory returning the configured storage adapter."""
    settings = get_settings()
    selected = (mode or settings.storage_mode).lower()
    if selected == "gcs":
        return GCSStorageAdapter()
    return LocalStorageAdapter()
