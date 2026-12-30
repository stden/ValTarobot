import boto3
from botocore.exceptions import ClientError

from logging_config import logger


def create_base_session(
        profile_name: str = None,
        region_name: str = None
) -> boto3.Session:
    """
    Creates a base boto3.Session using either an AWS CLI profile or environment credentials.

    Args:
        profile_name: Name of AWS CLI profile.
        region_name: AWS region for the session.

    Returns:
        A boto3.Session using the specified profile or default credentials.
    """
    session_kwargs = {}
    if profile_name:
        session_kwargs['profile_name'] = profile_name
    if region_name:
        session_kwargs['region_name'] = region_name
    return boto3.Session(**session_kwargs)


def create_sts_session(
        duration_seconds: int = 3600,
        profile_name: str = None,
        region_name: str = None
) -> boto3.Session:
    """
    Creates a new boto3.Session with temporary credentials obtained from STS based on a base session.

    Args:
        duration_seconds: Duration for the temporary session credentials.
        profile_name: AWS CLI profile for base credentials.
        region_name: AWS region for the session.

    Returns:
        A boto3.Session initialized with temporary credentials.
    """
    # Create base session (profile or env)
    base_session = create_base_session(profile_name=profile_name, region_name=region_name)
    sts = base_session.client('sts')

    # Request a session token
    response = sts.get_session_token(DurationSeconds=duration_seconds)
    creds = response['Credentials']

    # Return a new session with temporary creds
    return boto3.Session(
        aws_access_key_id=creds['AccessKeyId'],
        aws_secret_access_key=creds['SecretAccessKey'],
        aws_session_token=creds['SessionToken'],
        region_name=region_name
    )


def transfer_images(
        source_bucket: str,
        source_prefix: str,
        target_bucket: str,
        target_prefix: str = '',
        delete_source: bool = True,
        profile_name: str = None,
        aws_region: str = None,
        sts_duration: int = 3600,
):
    """
    Transfers image files from one S3 bucket/prefix to another using a fresh STS session.

    Args:
        source_bucket: Name of the source S3 bucket.
        source_prefix: Prefix in the source bucket.
        target_bucket: Name of the target S3 bucket.
        target_prefix: Prefix in the target bucket.
        delete_source: Whether to delete objects in source after copying.
        profile_name: AWS CLI profile for base credentials.
        aws_region: AWS region name.
        sts_duration: STS session token duration in seconds.
    """
    # Check base credentials validity by creating base session
    base_session = create_base_session(profile_name=profile_name, region_name=aws_region)
    try:
        # Validate base credentials by calling STS GetCallerIdentity
        base_session.client('sts').get_caller_identity()
    except ClientError as e:
        logger.error("Ошибка аутентификации базовых AWS-креденшел: %s", e)
        raise RuntimeError(
            "Не удалось аутентифицировать AWS. "
            "Проверьте, что AWS_ACCESS_KEY_ID и AWS_SECRET_ACCESS_KEY действительны "
            "или профиль '{}' настроен корректно.".format(profile_name or 'default')
        ) from e

    # Obtain a temporary STS session
    session = create_sts_session(
        duration_seconds=sts_duration,
        profile_name=profile_name,
        region_name=aws_region
    )
    s3_client = session.client('s3')
    paginator = s3_client.get_paginator('list_objects_v2')

    image_exts = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')

    try:
        for page in paginator.paginate(Bucket=source_bucket, Prefix=source_prefix):
            for obj in page.get('Contents', []):
                key = obj['Key']
                if not key.lower().endswith(image_exts):
                    continue

                suffix = key[len(source_prefix):].lstrip('/')
                dest_key = f"{target_prefix.rstrip('/')}/{suffix}" if target_prefix else suffix
                copy_source = {'Bucket': source_bucket, 'Key': key}

                try:
                    s3_client.copy_object(
                        Bucket=target_bucket,
                        Key=dest_key,
                        CopySource=copy_source
                    )
                    logger.info(f"Copied {key} -> {dest_key}")
                    if delete_source:
                        s3_client.delete_object(Bucket=source_bucket, Key=key)
                        logger.info(f"Deleted source object: {key}")
                except ClientError as e:
                    logger.error(f"Error copying/deleting {key}: {e}")
    except ClientError as e:
        code = e.response.get('Error', {}).get('Code')
        if code in ('InvalidToken', 'InvalidClientTokenId'):
            logger.error("Невалидный или истекший STS токен.")
            raise RuntimeError(
                "STS токен недействителен или истек. Попробуйте увеличить duration_seconds или проверить права."
            ) from e
        else:
            raise


if __name__ == '__main__':
    transfer_images(
        source_bucket='valtarobot-images-dev',
        source_prefix='images/',
        target_bucket='valtarobot',
        target_prefix='',
        delete_source=True,
        profile_name='default',  # или имя вашего профиля CLI
        aws_region='eu-north-1',  # укажите нужный регион, если необходимо
        sts_duration=3600,
    )
