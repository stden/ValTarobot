"""
Utility module for AWS S3 operations.
Provides functions for uploading, retrieving, and managing images in S3.
"""
import logging
import os
from typing import Optional, BinaryIO, Dict, Any, List

import boto3
from botocore.exceptions import ClientError

# Import configuration
from config import AWSConfig

# Setup logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_s3_client():
    """
    Creates and returns an S3 client using the configured AWS credentials.

    Returns:
        boto3.client: Configured S3 client
    """
    try:
        s3_client = boto3.client(
            's3',
            region_name=AWSConfig.REGION,
            aws_access_key_id=AWSConfig.ACCESS_KEY_ID,
            aws_secret_access_key=AWSConfig.SECRET_ACCESS_KEY
        )
        return s3_client
    except Exception as e:
        logger.error(f"Error creating S3 client: {e}")
        raise

def upload_image(file_path: str, object_name: Optional[str] = None) -> Optional[str]:
    """
    Upload a file to an S3 bucket.

    Args:
        file_path: Path to the file to upload
        object_name: S3 object name. If not specified, file_path's basename is used

    Returns:
        str: URL of the uploaded file or None if upload fails
    """
    # If object_name not provided, use file_path's basename
    if object_name is None:
        object_name = os.path.basename(file_path)

    # Make sure object_name is in the images folder
    if not object_name.startswith(AWSConfig.S3_IMAGES_PREFIX):
        object_name = f'{AWSConfig.S3_IMAGES_PREFIX}{object_name}'

    # Get S3 client
    s3_client = get_s3_client()

    try:
        # Upload the file
        s3_client.upload_file(file_path, AWSConfig.S3_BUCKET_NAME, object_name)

        # Generate the URL for the uploaded file
        url = f"https://{AWSConfig.S3_BUCKET_NAME}.s3.{AWSConfig.REGION}.amazonaws.com/{object_name}"
        logger.info(f"File uploaded successfully: {url}")
        return url
    except ClientError as e:
        logger.error(f"Error uploading file to S3: {e}")
        return None

def upload_fileobj(file_obj: BinaryIO, object_name: str) -> Optional[str]:
    """
    Upload a file-like object to an S3 bucket.

    Args:
        file_obj: File-like object to upload
        object_name: S3 object name

    Returns:
        str: URL of the uploaded file or None if upload fails
    """
    # Make sure object_name is in the images folder
    if not object_name.startswith(AWSConfig.S3_IMAGES_PREFIX):
        object_name = f'{AWSConfig.S3_IMAGES_PREFIX}{object_name}'

    # Get S3 client
    s3_client = get_s3_client()

    try:
        # Upload the file object
        s3_client.upload_fileobj(file_obj, AWSConfig.S3_BUCKET_NAME, object_name)

        # Generate the URL for the uploaded file
        url = f"https://{AWSConfig.S3_BUCKET_NAME}.s3.{AWSConfig.REGION}.amazonaws.com/{object_name}"
        logger.info(f"File object uploaded successfully: {url}")
        return url
    except ClientError as e:
        logger.error(f"Error uploading file object to S3: {e}")
        return None

def delete_image(object_name: str) -> bool:
    """
    Delete a file from an S3 bucket.

    Args:
        object_name: S3 object name to delete

    Returns:
        bool: True if deletion was successful, False otherwise
    """
    # Make sure object_name is in the images folder
    if not object_name.startswith(AWSConfig.S3_IMAGES_PREFIX):
        object_name = f'{AWSConfig.S3_IMAGES_PREFIX}{object_name}'

    # Get S3 client
    s3_client = get_s3_client()

    try:
        # Delete the file
        s3_client.delete_object(Bucket=AWSConfig.S3_BUCKET_NAME, Key=object_name)
        logger.info(f"File deleted successfully: {object_name}")
        return True
    except ClientError as e:
        logger.error(f"Error deleting file from S3: {e}")
        return False

def get_image_url(object_name: str) -> str:
    """
    Generate the URL for an object in the S3 bucket.

    Args:
        object_name: S3 object name

    Returns:
        str: URL of the object
    """
    # Make sure object_name is in the images folder
    if not object_name.startswith(AWSConfig.S3_IMAGES_PREFIX):
        object_name = f'{AWSConfig.S3_IMAGES_PREFIX}{object_name}'

    return f"https://{AWSConfig.S3_BUCKET_NAME}.s3.{AWSConfig.REGION}.amazonaws.com/{object_name}"

def check_s3_connection() -> bool:
    """
    Check if the S3 connection is working properly.

    Returns:
        bool: True if connection is successful, False otherwise
    """
    try:
        s3_client = get_s3_client()
        # Try to list buckets as a simple check
        s3_client.list_buckets()
        logger.info("S3 connection successful")
        return True
    except Exception as e:
        logger.error(f"S3 connection failed: {e}")
        return False

def ensure_bucket_exists() -> bool:
    """
    Ensure that the configured S3 bucket exists, creating it if necessary.

    Returns:
        bool: True if bucket exists or was created successfully, False otherwise
    """
    s3_client = get_s3_client()

    try:
        # Check if bucket exists
        s3_client.head_bucket(Bucket=AWSConfig.S3_BUCKET_NAME)
        logger.info(f"Bucket {AWSConfig.S3_BUCKET_NAME} already exists")
        return True
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code')

        # If bucket doesn't exist (404) or we don't have permission to check (403)
        if error_code == '404' or error_code == '403':
            try:
                # Create the bucket
                s3_client.create_bucket(
                    Bucket=AWSConfig.S3_BUCKET_NAME,
                    CreateBucketConfiguration={'LocationConstraint': AWSConfig.REGION}
                )
                logger.info(f"Bucket {AWSConfig.S3_BUCKET_NAME} created successfully")

                # Set bucket policy to allow public read access
                bucket_policy = {
                    'Version': '2012-10-17',
                    'Statement': [{
                        'Sid': 'PublicReadGetObject',
                        'Effect': 'Allow',
                        'Principal': '*',
                        'Action': ['s3:GetObject'],
                        'Resource': [f'arn:aws:s3:::{AWSConfig.S3_BUCKET_NAME}/*']
                    }]
                }

                # Convert policy to JSON string
                import json
                bucket_policy_string = json.dumps(bucket_policy)

                # Set the policy
                s3_client.put_bucket_policy(
                    Bucket=AWSConfig.S3_BUCKET_NAME,
                    Policy=bucket_policy_string
                )
                logger.info(f"Public read policy set for bucket {AWSConfig.S3_BUCKET_NAME}")

                return True
            except ClientError as create_error:
                logger.error(f"Error creating bucket {AWSConfig.S3_BUCKET_NAME}: {create_error}")
                return False
        else:
            logger.error(f"Error checking bucket {AWSConfig.S3_BUCKET_NAME}: {e}")
            return False

def get_object_key_from_url(url: str) -> Optional[str]:
    """
    Extract the object key from an S3 URL.

    Args:
        url: S3 URL

    Returns:
        str: Object key or None if URL is not a valid S3 URL
    """
    if not url:
        return None

    # Check if it's an S3 URL
    if AWSConfig.S3_BUCKET_NAME in url and '.s3.' in url:
        # Extract the object key (everything after the bucket name in the path)
        parts = url.split(f"{AWSConfig.S3_BUCKET_NAME}.s3.{AWSConfig.REGION}.amazonaws.com/")
        if len(parts) > 1:
            return parts[1]

    return None

def list_images(prefix: str = None) -> List[Dict[str, Any]]:
    """
    List all images in the S3 bucket with the given prefix.

    Args:
        prefix: Prefix to filter objects (default: AWSConfig.S3_IMAGES_PREFIX)

    Returns:
        List[Dict]: List of dictionaries containing image information
    """
    # Use the configured images prefix if none is provided
    if prefix is None:
        prefix = AWSConfig.S3_IMAGES_PREFIX

    s3_client = get_s3_client()

    try:
        response = s3_client.list_objects_v2(
            Bucket=AWSConfig.S3_BUCKET_NAME,
            Prefix=prefix
        )

        if 'Contents' not in response:
            return []

        images = []
        for obj in response['Contents']:
            # Generate URL for each object
            url = get_image_url(obj['Key'])

            images.append({
                'key': obj['Key'],
                'url': url,
                'size': obj['Size'],
                'last_modified': obj['LastModified'].isoformat()
            })

        return images
    except ClientError as e:
        logger.error(f"Error listing images in S3: {e}")
        return []

def migrate_image_to_s3(image_url: str) -> Optional[str]:
    """
    Migrate an image from an external URL to S3.

    Args:
        image_url: External image URL

    Returns:
        str: New S3 URL or None if migration fails
    """
    if not image_url:
        return None

    # Check if it's already an S3 URL
    if AWSConfig.S3_BUCKET_NAME in image_url and '.s3.' in image_url:
        return image_url

    try:
        import requests
        from io import BytesIO

        # Download the image with a timeout
        response = requests.get(image_url, stream=True, timeout=10)  # Add 10 second timeout
        if response.status_code != 200:
            logger.error(f"Failed to download image from {image_url}: {response.status_code}")
            return None

        # Generate a unique filename
        import uuid
        from urllib.parse import urlparse

        # Try to keep the original filename if possible
        parsed_url = urlparse(image_url)
        original_filename = os.path.basename(parsed_url.path)

        # If no filename or it's invalid, generate a random one
        if not original_filename or '.' not in original_filename:
            original_filename = f"{uuid.uuid4()}.jpg"

        # Create a unique object name
        object_name = f"{AWSConfig.S3_IMAGES_PREFIX}{uuid.uuid4()}-{original_filename}"

        # Upload to S3
        file_obj = BytesIO(response.content)
        return upload_fileobj(file_obj, object_name)
    except Exception as e:
        logger.error(f"Error migrating image to S3: {e}")
        return None

def generate_card_image(card_name: str, is_reversed: bool = False) -> Optional[str]:
    """
    Generate an image for a tarot card using OpenAI's DALL-E and upload it to S3.

    Args:
        card_name: Name of the tarot card
        is_reversed: Whether the card is reversed

    Returns:
        str: S3 URL of the generated image or None if generation fails
    """
    try:
        import openai
        from io import BytesIO
        import uuid
        import requests

        # Get OpenAI API key from environment
        openai.api_key = os.environ.get("OPENAI_API_KEY")
        if not openai.api_key:
            logger.error("OpenAI API key not found in environment variables")
            return None

        # Create a prompt for DALL-E
        orientation = "reversed" if is_reversed else "upright"
        prompt = f"A detailed, mystical tarot card image of '{card_name}' in {orientation} position. Artistic, symbolic, with rich colors and magical elements."

        logger.info(f"Generating image for card: {card_name} ({orientation})")

        # Generate image using DALL-E
        response = openai.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )

        # Get the image URL from the response
        image_url = response.data[0].url

        # Download the generated image
        image_response = requests.get(image_url, timeout=10)
        if image_response.status_code != 200:
            logger.error(f"Failed to download generated image: {image_response.status_code}")
            return None

        # Create a unique filename
        filename = f"tarot_{card_name.lower().replace(' ', '_')}_{uuid.uuid4()}.png"
        object_name = f"{AWSConfig.S3_IMAGES_PREFIX}{filename}"

        # Upload to S3
        file_obj = BytesIO(image_response.content)
        s3_url = upload_fileobj(file_obj, object_name)

        if s3_url:
            logger.info(f"Successfully generated and uploaded image for {card_name}: {s3_url}")
        else:
            logger.error(f"Failed to upload generated image for {card_name}")

        return s3_url

    except Exception as e:
        logger.error(f"Error generating image for card {card_name}: {e}")
        return None

if __name__ == "__main__":
    # Simple test to check S3 connection
    if check_s3_connection():
        print("S3 connection successful")

        # Ensure bucket exists
        if ensure_bucket_exists():
            print(f"Bucket {AWSConfig.S3_BUCKET_NAME} is ready")
        else:
            print(f"Failed to ensure bucket {AWSConfig.S3_BUCKET_NAME} exists")
    else:
        print("S3 connection failed")
