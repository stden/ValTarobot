import os

import boto3
import openai
from botocore.exceptions import ClientError

from logging_config import logger

SOURCE_BUCKET = os.getenv('SOURCE_BUCKET', 'valtarobot')
SOURCE_PREFIX = os.getenv('SOURCE_PREFIX', '')  # e.g. 'images/' if images are under a prefix
IMAGE_EXTS = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')

# AWS region from environment; credentials from AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN
AWS_REGION = os.getenv('AWS_REGION')
# OpenAI key from environment
openai.api_key = os.getenv('OPENAI_API_KEY')


def create_boto3_session() -> boto3.Session:
    """
    Creates a boto3.Session using environment credentials and specified region.
    Removes AWS_SESSION_TOKEN from environment to avoid using stale tokens.
    """
    os.environ.pop('AWS_SESSION_TOKEN', None)
    session_kwargs = {}
    if AWS_REGION:
        session_kwargs['region_name'] = AWS_REGION
    return boto3.Session(**session_kwargs)


def get_short_name(original_key: str) -> str:
    """
    Generates a short descriptive English filename via OpenAI based on the original key.
    Uses the new openai>=1.0.0 interface.
    """
    base = os.path.splitext(os.path.basename(original_key))[0]
    prompt = (
        f"Generate a short descriptive English name (2-3 words), lowercase, hyphen-separated, "
        f"alphanumeric only, for image file '{base}'. Do not include extension."
    )
    try:
        # Use new OpenAI v1 interface
        resp = openai.chat.completions.create(
            model='gpt-4o-mini',
            messages=[
                {'role': 'system', 'content': 'You create short S3-friendly names.'},
                {'role': 'user', 'content': prompt}
            ],
            max_tokens=10,
            temperature=0.7
        )
        # Extract content
        name = resp.choices[0].message.content.strip().lower()
        sanitized = ''.join(c for c in name if c.isalnum() or c == '-')
        if not sanitized:
            raise ValueError("Empty name returned from OpenAI")
    except Exception as e:
        logger.error(f"OpenAI error for '{base}': {e}")
        import uuid
        sanitized = f"{base}-{str(uuid.uuid4())[:8]}"
    ext = os.path.splitext(original_key)[1].lower()
    return sanitized + ext


def rename_images():
    """
    Renames all images in the S3 bucket by copying with new names,
    setting them public-read, and deleting old keys.
    Uses AWS credentials and region from environment.
    """
    session = create_boto3_session()
    s3_client = session.client('s3')
    s3_resource = session.resource('s3')
    bucket = s3_resource.Bucket(SOURCE_BUCKET)

    for obj in bucket.objects.filter(Prefix=SOURCE_PREFIX):
        key = obj.key
        if not key.lower().endswith(IMAGE_EXTS):
            continue
        new_name = get_short_name(key)
        new_key = f"{SOURCE_PREFIX.rstrip('/')}/{new_name}" if SOURCE_PREFIX else new_name
        try:
            # Copy to new key with public-read ACL
            s3_client.copy_object(
                Bucket=SOURCE_BUCKET,
                CopySource={'Bucket': SOURCE_BUCKET, 'Key': key},
                Key=new_key,
                ACL='public-read'
            )
            logger.info(f"Renamed {key} -> {new_key} and set public-read")
            # Optionally, ensure ACL is public-read (redundant)
            # s3_client.put_object_acl(Bucket=SOURCE_BUCKET, Key=new_key, ACL='public-read')
            # Delete old object
            s3_client.delete_object(Bucket=SOURCE_BUCKET, Key=key)
        except ClientError as e:
            logger.error(f"Failed to rename {key}: {e}")


if __name__ == '__main__':
    if not openai.api_key:
        raise RuntimeError('OPENAI_API_KEY must be set in environment.')
    if not AWS_REGION:
        logger.warning('AWS_REGION not set; using default region from AWS config.')
    rename_images()
