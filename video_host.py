"""Public hosting for a video a publisher has to download itself (Repliz takes
a URL, and this server sits behind the team login). Any S3-compatible bucket;
its lifecycle rule deletes the files after MEDIA_HOST_DAYS.
"""
import mimetypes
import os
import uuid

import boto3

_NAMES = ("MEDIA_HOST_ENDPOINT", "MEDIA_HOST_KEY_ID", "MEDIA_HOST_SECRET",
          "MEDIA_HOST_BUCKET", "MEDIA_HOST_PUBLIC_URL")


def _config():
    values = [os.environ.get(name, "").strip() for name in _NAMES]
    return values if all(values) else None


def enabled() -> bool:
    return _config() is not None


def kept_days() -> int:
    return int(os.environ.get("MEDIA_HOST_DAYS", "7"))


def upload(path) -> str:
    """Upload a local file under an unguessable name; returns its public URL."""
    endpoint, key_id, secret, bucket, public_url = _config()
    client = boto3.client("s3", endpoint_url=endpoint, region_name="auto",
                          aws_access_key_id=key_id, aws_secret_access_key=secret)
    name = f"clips/{uuid.uuid4().hex}{os.path.splitext(path)[1]}"
    content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    client.upload_file(path, bucket, name, ExtraArgs={"ContentType": content_type})
    return f"{public_url.rstrip('/')}/{name}"
