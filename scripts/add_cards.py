import decimal
import json
import logging
import os

import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

# --- Configuration from environment ---
DYNAMO_TABLE = os.getenv('DYNAMO_TABLE', 'Tarot-Cards')
AWS_REGION = os.getenv('AWS_REGION')
INPUT_FILE = os.getenv('INPUT_FILE', 'cards.json')  # JSON file with list of card objects

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def get_dynamodb_table():
    """
    Returns a DynamoDB Table resource using available AWS credentials.
    Clears any stale AWS_SESSION_TOKEN to avoid invalid token errors.
    Validates access by describing the table.
    """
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
    # Validate access
    try:
        _ = table.table_status
    except ClientError as e:
        logging.error(f"AWS authentication error when accessing table: {e}")
        raise RuntimeError(
            "AWS credentials are invalid or expired. "
            "Please verify AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, and AWS_SESSION_TOKEN, "
            "or set AWS_PROFILE if using named profile."
        ) from e
    return table


def load_cards(file_path):
    """
    Loads list of card data from a JSON file.
    """
    with open(file_path, encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError('Input JSON must be an array of card objects')
    return data


def card_exists(table, key_name, key_value):
    """
    Checks if an item with given key exists by GetItem if possible, else by scanning.
    """
    try:
        # Try direct GetItem
        resp = table.get_item(Key={key_name: key_value})
        return 'Item' in resp
    except ClientError as e:
        # Fallback to scan if invalid key schema
        logging.debug(f"GetItem failed, falling back to scan for {key_name}={key_value}: {e}")
        try:
            resp = table.scan(
                FilterExpression=Attr(key_name).eq(key_value),
                ProjectionExpression='#k',
                ExpressionAttributeNames={'#k': key_name},
                Limit=1
            )
            return bool(resp.get('Items'))
        except ClientError as ex:
            logging.error(f"Error scanning for existence of {key_name}={key_value}: {ex}")
            return False


def get_next_id(table, id_field='id'):
    """
    Retrieves the maximum existing id from the table and returns next id as int.
    Scans all items projecting the id attribute.
    """
    paginator = table.meta.client.get_paginator('scan')
    max_id = 0
    for page in paginator.paginate(TableName=DYNAMO_TABLE, ProjectionExpression=id_field):
        for item in page.get('Items', []):
            # DynamoDB JSON to python
            val = item.get(id_field)
            if isinstance(val, dict) and 'N' in val:
                num = int(val['N'])
            elif isinstance(val, decimal.Decimal):
                num = int(val)
            else:
                try:
                    num = int(val)
                except (ValueError, TypeError):
                    continue
            if num > max_id:
                max_id = num
    return max_id + 1


def add_cards(cards):
    """
    Adds card items to DynamoDB using batch_writer, skipping those already present.
    Handles assigning sequential 'id' if table's key schema requires it.
    """
    table = get_dynamodb_table()
    key_schema = table.key_schema
    # Determine partition key name
    partition_key = next(k['AttributeName'] for k in key_schema if k['KeyType'] == 'HASH')
    # Prepare sequential ID if needed
    next_id = None
    if partition_key == 'id':
        next_id = get_next_id(table, id_field='id')
        logging.info(f"Starting new IDs from {next_id}")

    added = 0
    skipped = 0
    with table.batch_writer() as batch:
        for card in cards:
            # Determine key value
            if partition_key == 'name':
                key_val = card.get('name')
            elif partition_key == 'id':
                # assign id
                card['id'] = next_id
                key_val = next_id
                next_id += 1
            else:
                logging.error(f"Unsupported partition key: {partition_key}")
                raise RuntimeError(f"Unsupported partition key: {partition_key}")

            # Check existence
            if card_exists(table, partition_key, key_val):
                skipped += 1
                logging.info(f"Item exists, skipping: {partition_key}={key_val}")
                continue

            # Put item
            try:
                batch.put_item(Item=card)
                added += 1
                logging.info(f"Queued new item: {partition_key}={key_val}")
            except ClientError as e:
                logging.error(f"Failed to queue item {partition_key}={key_val}: {e}")
    logging.info("Finished processing cards: %d added, %d skipped", added, skipped)


if __name__ == '__main__':
    if not AWS_REGION:
        logging.warning('AWS_REGION not set; using default AWS region configuration')
    if not os.path.isfile(INPUT_FILE):
        logging.error('Input file not found: %s', INPUT_FILE)
        exit(1)
    try:
        cards = load_cards(INPUT_FILE)
        add_cards(cards)
    except Exception as e:
        logging.error('Error adding cards: %s', e)
        raise
