"""Private object storage abstraction (S3/R2 in production, ephemeral memory in dev/test)."""

import asyncio
import uuid
from typing import Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ObjectStorage(Protocol):
    async def put_bytes(self, key: str, data: bytes, content_type: str) -> str: ...
    async def delete_object(self, key: str) -> None: ...


class InMemoryDevStorage:
    """Ephemeral in-memory store for development/tests only (never local disk persistence)."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[bytes, str]] = {}

    async def put_bytes(self, key: str, data: bytes, content_type: str) -> str:
        self._store[key] = (data, content_type)
        return key

    async def delete_object(self, key: str) -> None:
        self._store.pop(key, None)


class S3CompatibleStorage:
    """Private S3 / Cloudflare R2 object storage using boto3."""

    def __init__(self) -> None:
        settings = get_settings()
        client_kwargs: dict = {
            "aws_access_key_id": settings.storage_access_key,
            "aws_secret_access_key": settings.storage_secret_key,
            "region_name": settings.storage_region or "auto",
        }
        if settings.storage_endpoint_url:
            client_kwargs["endpoint_url"] = settings.storage_endpoint_url
        self._bucket = settings.storage_bucket
        self._is_s3 = settings.storage_provider == "s3"
        self._client = boto3.client("s3", **client_kwargs)

    async def put_bytes(self, key: str, data: bytes, content_type: str) -> str:
        def _upload() -> None:
            kwargs: dict = {
                "Bucket": self._bucket,
                "Key": key,
                "Body": data,
                "ContentType": content_type,
            }
            if self._is_s3:
                kwargs["ACL"] = "private"
            self._client.put_object(**kwargs)

        try:
            await asyncio.to_thread(_upload)
            return key
        except (BotoCoreError, ClientError) as exc:
            logger.error("Object storage upload failed", extra={"extra_data": {"error": str(exc)}})
            raise RuntimeError("Failed to upload file to private object storage.") from exc

    async def delete_object(self, key: str) -> None:
        def _delete() -> None:
            self._client.delete_object(Bucket=self._bucket, Key=key)

        try:
            await asyncio.to_thread(_delete)
        except (BotoCoreError, ClientError) as exc:
            logger.warning("Object storage delete failed", extra={"extra_data": {"error": str(exc)}})


_memory_storage = InMemoryDevStorage()


def get_object_storage() -> ObjectStorage:
    settings = get_settings()
    if settings.storage_provider in ("s3", "r2"):
        return S3CompatibleStorage()
    return _memory_storage


def build_storage_key(user_id: str, prefix: str, filename: str) -> str:
    safe_ext = ""
    if "." in filename:
        ext = filename.rsplit(".", 1)[-1].lower()
        if ext in {"pdf", "docx"}:
            safe_ext = f".{ext}"
    return f"{prefix}/{user_id}/{uuid.uuid4().hex}{safe_ext}"
