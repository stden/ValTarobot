
#!/usr/bin/env python3
"""
Script to test AWS region configuration.
"""
import os
import boto3
import logging

# Set up logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

def test_boto3_region():
    """Test boto3 client region configuration."""
    # Print environment variables
    logger.info(f"AWS_REGION: {os.environ.get('AWS_REGION')}")
    logger.info(f"AWS_DEFAULT_REGION: {os.environ.get('AWS_DEFAULT_REGION')}")
    
    # Create a DynamoDB client with explicit region
    dynamodb = boto3.client('dynamodb', region_name='eu-north-1')
    logger.info(f"DynamoDB client region: {dynamodb.meta.region_name}")
    
    # Try listing tables
    try:
        tables = dynamodb.list_tables()
        logger.info(f"Tables found: {tables.get('TableNames', [])}")
    except Exception as e:
        logger.error(f"Error listing tables: {e}")

if __name__ == "__main__":
    test_boto3_region()
