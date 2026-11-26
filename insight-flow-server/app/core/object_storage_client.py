from functools import lru_cache

import boto3
from botocore.client import BaseClient, Config
from fastapi import HTTPException, status

from app.core.config import get_settings


@lru_cache
def get_object_storage_client() -> BaseClient:
    """S3-compatible client pointed at Neon Object Storage."""
    settings = get_settings()
    access_key = settings.aws_access_key_id.strip()
    secret_key = settings.aws_secret_access_key.strip()
    endpoint = settings.aws_endpoint_url_s3.strip()
    region = settings.aws_region.strip()
    if not access_key or not secret_key or not endpoint or not region:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Neon Object Storage is not configured",
        )
    return boto3.client(
        "s3",
        region_name=region,
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(s3={"addressing_style": "path"}),
    )
