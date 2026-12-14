#!/usr/bin/env python3
"""
rename_tarot_keys.py

Скрипт для переименования значений поля 'key' в таблице DynamoDB.
DynamoDB не позволяет обновлять partition key напрямую,
поэтому создаём новую запись с новым ключом и удаляем старую.
"""
import argparse
import os
import sys

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, EndpointConnectionError

# Маппинг старых ключей → новых
KEY_MAPPING = {
    "suit": "judgement",
    "mir": "the_world",
    "mag": "the_magician",
    "page_mach": "page_of_swords",
    "page_jezzlov": "page_of_wands",
    "double_of_swords": "two_of_swords",
    "double_wands_two": "two_of_wands",
    "double_pentacles": "two_of_pentacles",
    "double_of_cups": "two_of_cups",
    "seventh_wands": "seven_of_wands",
    # Добавьте остальные
}


def parse_args():
    parser = argparse.ArgumentParser(description="Переименовать ключи в таблице DynamoDB.")
    parser.add_argument("--table", required=True, help="Имя таблицы DynamoDB.")
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"),
                        help="Регион AWS (по умолчанию из AWS_REGION или us-east-1).")
    return parser.parse_args()


def rename_keys(table_name, region):
    try:
        dynamodb = boto3.resource("dynamodb", region_name=region)
        table = dynamodb.Table(table_name)
        # Проверим существование таблицы
        table.load()
    except NoCredentialsError:
        print("❌ AWS credentials not found.")
        sys.exit(1)
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"❌ Table '{table_name}' not found in region {region}.")
            sys.exit(1)
        else:
            raise
    except EndpointConnectionError as e:
        print(f"❌ Unable to connect to endpoint: {e}")
        sys.exit(1)

    paginator = table.meta.client.get_paginator('scan')
    scan_kwargs = {
        'TableName': table_name,
        'ProjectionExpression': "#k, description, image_url, #n, reversed_meaning, upright_meaning",
        'ExpressionAttributeNames': {'#k': 'key', '#n': 'name'}
    }

    for page in paginator.paginate(**scan_kwargs):
        for item in page.get('Items', []):
            old_key = item['key']
            if old_key not in KEY_MAPPING:
                continue

            new_key = KEY_MAPPING[old_key]
            print(f"🔄 Renaming '{old_key}' → '{new_key}'")

            new_item = item.copy()
            new_item['key'] = new_key

            # Создаём новую запись
            try:
                table.put_item(
                    Item=new_item,
                    ConditionExpression="attribute_not_exists(#k)",
                    ExpressionAttributeNames={'#k': 'key'}
                )
            except ClientError as e:
                if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                    print(f"  ⚠️ New item '{new_key}' already exists, пропускаем.")
                else:
                    print(f"  ❌ Error putting new item: {e}")
                    continue

            # Удаляем старую запись
            try:
                table.delete_item(
                    Key={'key': old_key},
                    ConditionExpression="attribute_exists(#k)",
                    ExpressionAttributeNames={'#k': 'key'}
                )
            except ClientError as e:
                print(f"  ⚠️ Error deleting '{old_key}': {e.response['Error']['Message']}")


if __name__ == '__main__':
    rename_keys('Tarot-Cards', 'eu-north-1')
