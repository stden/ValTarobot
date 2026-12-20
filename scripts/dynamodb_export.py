import decimal
import json
import logging
import os

import boto3
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError

# --- Configuration from environment ---
DYNAMO_TABLE = os.getenv('DYNAMO_TABLE', 'Tarot-Cards')
AWS_REGION = os.getenv('AWS_REGION')
OUTPUT_FILE = os.getenv('OUTPUT_FILE', 'tarot_cards.json')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


class DecimalEncoder(json.JSONEncoder):
    """
    JSONEncoder subclass that knows how to encode decimal.Decimal as int or float.
    """

    def default(self, o):
        if isinstance(o, decimal.Decimal):
            # Convert to int if no fractional part, else float
            if o == o.to_integral_value():
                return int(o)
            else:
                return float(o)
        return super().default(o)


def create_dynamodb_client() -> boto3.client:
    """
    Creates a DynamoDB client using AWS_PROFILE or environment credentials.
    Clears any stale AWS_SESSION_TOKEN to avoid invalid token errors.
    Validates credentials via ListTables.
    """
    # Remove stale session token
    os.environ.pop('AWS_SESSION_TOKEN', None)

    # Build session kwargs
    session_kwargs = {}
    aws_profile = os.getenv('AWS_PROFILE')
    if aws_profile:
        session_kwargs['profile_name'] = aws_profile
    if AWS_REGION:
        session_kwargs['region_name'] = AWS_REGION

    # Create session and client
    session = boto3.Session(**session_kwargs)
    client = session.client('dynamodb')

    # Validate credentials
    try:
        client.list_tables(Limit=1)
        return client
    except ClientError as e:
        code = e.response.get('Error', {}).get('Code', '')
        if code in ('UnrecognizedClientException', 'InvalidClientTokenId'):
            logging.error(f"AWS authentication error: {e}")
            raise RuntimeError(
                "AWS credentials are invalid or expired. "
                "Please verify AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY, "
                "or set AWS_PROFILE for a valid profile, and remove AWS_SESSION_TOKEN if not using temp tokens."
            ) from e
        raise


def export_table_to_json(table_name: str, output_file: str):
    """
    Scans the entire DynamoDB table and writes all items to a JSON file.
    Handles pagination transparently and serializes Decimal values.
    """
    client = create_dynamodb_client()
    deserializer = TypeDeserializer()
    items = []
    paginator = client.get_paginator('scan')
    try:
        for page in paginator.paginate(TableName=table_name):
            for raw_item in page.get('Items', []):
                item = {k: deserializer.deserialize(v) for k, v in raw_item.items()}
                items.append(item)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=2, cls=DecimalEncoder)
        logging.info(f"Exported {len(items)} items to {output_file}")
    except ClientError as e:
        code = e.response.get('Error', {}).get('Code', '')
        logging.error(f"DynamoDB scan error ({code}): {e}")
        if code in ('UnrecognizedClientException', 'InvalidClientTokenId'):
            raise RuntimeError(
                "Failed to scan DynamoDB table due to invalid or expired credentials. "
                "Please re-authenticate AWS credentials."
            ) from e
        raise


if __name__ == '__main__':
    if not AWS_REGION:
        logging.warning('AWS_REGION not set; using default AWS configuration region.')
    logging.info(f"Starting export of DynamoDB table '{DYNAMO_TABLE}' to '{OUTPUT_FILE}'")
    try:
        export_table_to_json(DYNAMO_TABLE, OUTPUT_FILE)
    except RuntimeError as e:
        logging.error(e)
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise
