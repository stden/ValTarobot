import logging
import os

import boto3
from botocore.exceptions import ClientError

# --- Configuration from environment ---
DYNAMO_TABLE = os.getenv('DYNAMO_TABLE', 'Tarot-Buttons')
AWS_REGION = os.getenv('AWS_REGION')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def get_dynamodb_table():
    """
    Returns a DynamoDB Table resource using environment or profile credentials.
    Removes any stale AWS_SESSION_TOKEN to avoid invalid token errors.
    """
    # Clear stale session token if present
    os.environ.pop('AWS_SESSION_TOKEN', None)

    session_kwargs = {}
    aws_profile = os.getenv('AWS_PROFILE')
    if aws_profile:
        session_kwargs['profile_name'] = aws_profile
    if AWS_REGION:
        session_kwargs['region_name'] = AWS_REGION
    session = boto3.Session(**session_kwargs)
    dynamodb = session.resource('dynamodb')
    table = dynamodb.Table(DYNAMO_TABLE)

    # Validate credentials by a lightweight call
    try:
        _ = table.table_status  # triggers a DescribeTable under the hood
    except ClientError as e:
        code = e.response.get('Error', {}).get('Code', '')
        if code in ('UnrecognizedClientException', 'InvalidClientTokenId'):
            logging.error(f"AWS authentication error: {e}")
            raise RuntimeError(
                "AWS credentials are invalid or expired. "
                "Please verify AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY, "
                "or set AWS_PROFILE, and remove AWS_SESSION_TOKEN if not using temporary tokens."
            ) from e
        else:
            raise
    return table


COLUMN = 'updated_at'


def remove_created_at():
    """
    Scans the DynamoDB table and removes the 'created_at' attribute from each item.
    """
    table = get_dynamodb_table()
    scan_kwargs = {}
    removed_count = 0

    while True:
        try:
            response = table.scan(**scan_kwargs)
        except ClientError as e:
            logging.error(f"DynamoDB scan error: {e}")
            raise

        for item in response.get('Items', []):
            # Build key from table's key schema
            key = {key_def['AttributeName']: item[key_def['AttributeName']] for key_def in table.key_schema}
            try:
                table.update_item(
                    Key=key,
                    UpdateExpression=f'REMOVE {COLUMN}',
                    ConditionExpression=f'attribute_exists({COLUMN})'
                )
                removed_count += 1
                logging.info(f"Removed '{COLUMN}' from item: {key}")
            except ClientError as e:
                code = e.response['Error']['Code']
                # Skip if attribute doesn't exist
                if code not in ('ConditionalCheckFailedException', 'ValidationException'):
                    logging.error(f"Failed updating item {key}: {e}")
                    raise

        # Check for more pages
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            break
        scan_kwargs['ExclusiveStartKey'] = last_key

    logging.info(f"Completed removal of '{COLUMN}' from {removed_count} items.")


if __name__ == '__main__':
    if not AWS_REGION:
        logging.warning('AWS_REGION not set; using default AWS configuration region.')
    logging.info(f"Starting removal of 'created_at' attribute in table '{DYNAMO_TABLE}'")
    try:
        remove_created_at()
    except RuntimeError as e:
        logging.error(e)
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise
