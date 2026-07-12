"""Optional S3/Cloudflare R2 object storage for explicitly saved PDFs."""

from __future__ import annotations

import os
import uuid


class StorageUnavailable(RuntimeError):
    """Raised when persistent storage has not been configured."""


class ObjectStorage:
    """Small S3-compatible storage adapter with private objects only."""

    def __init__(self) -> None:
        self.bucket = os.getenv("S3_BUCKET", "")
        self.endpoint = os.getenv("S3_ENDPOINT_URL") or None
        self.region = os.getenv("S3_REGION", "auto")

    @property
    def configured(self) -> bool:
        return bool(self.bucket and os.getenv("AWS_ACCESS_KEY_ID") and os.getenv("AWS_SECRET_ACCESS_KEY"))

    def _client(self):  # type: ignore[no-untyped-def]
        if not self.configured:
            raise StorageUnavailable("Persistent PDF storage is not configured.")
        import boto3

        return boto3.client("s3", endpoint_url=self.endpoint, region_name=self.region)

    def put_pdf(self, user_id: str, content: bytes) -> str:
        key = f"users/{user_id}/computations/{uuid.uuid4()}.pdf"
        request = {
            "Bucket": self.bucket,
            "Key": key,
            "Body": content,
            "ContentType": "application/pdf",
            "CacheControl": "no-store",
        }
        # Cloudflare R2 encrypts every object automatically and rejects the
        # standard S3 SSE header. AWS S3 accepts and uses the explicit header.
        if not (self.endpoint and "r2.cloudflarestorage.com" in self.endpoint.lower()):
            request["ServerSideEncryption"] = "AES256"
        self._client().put_object(
            **request,
        )
        return key

    def get_pdf(self, key: str) -> bytes:
        body = self._client().get_object(Bucket=self.bucket, Key=key)["Body"]
        return body.read()

    def delete(self, key: str) -> None:
        self._client().delete_object(Bucket=self.bucket, Key=key)


storage = ObjectStorage()
