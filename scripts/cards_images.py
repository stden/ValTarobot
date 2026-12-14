#!/usr/bin/env python3
"""
Script to populate or generate Tarot card images and update 'image_url' in DynamoDB table 'Tarot-Cards'.

For each item in the table:
1. List all .png files in the S3 bucket.
2. Use OpenAI GPT-4.1 Nano to select the best matching existing image filename for the card (based on 'key' and 'description').
3. If no suitable image exists, generate a new PNG via OpenAI Images at 512x298 px from the card description and upload to S3.
4. Update the DynamoDB item with the S3 URL of the chosen or generated image.
"""
import os

import boto3
import requests
from logging_config import logger
from openai import OpenAI

# Configuration
REGION = os.getenv('AWS_REGION', 'eu-north-1')
TABLE_NAME = os.getenv('TABLE_NAME', 'Tarot-Cards')
S3_BUCKET = os.getenv('S3_BUCKET', 'valtarobot')
OPENAI_MODEL = 'gpt-4.1-nano'
IMAGE_SIZE = '512x512'

# Initialize clients
dynamo = boto3.resource('dynamodb', region_name=REGION)
table = dynamo.Table(TABLE_NAME)
s3 = boto3.client('s3', region_name=REGION)
openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))


def list_existing_images():
    """Return list of .png keys in S3 bucket."""
    paginator = s3.get_paginator('list_objects_v2')
    keys = []
    for page in paginator.paginate(Bucket=S3_BUCKET):
        for obj in page.get('Contents', []):
            key = obj['Key']
            if key.lower().endswith('.png'):
                keys.append(key)
    return keys


def choose_image_filename(key, description, available_keys):
    """Use OpenAI to choose the best matching filename, or 'None'."""
    prompt = (
        "You are given a tarot card key and description, and a list of image filenames. "
        "Choose the filename that best matches the card, or 'None' if no match. "
        f"Card key: {key}\nDescription: {description}\nFilenames: {available_keys}"  # list format
    )
    resp = openai_client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{'role': 'user', 'content': prompt}],
        temperature=0
    )
    choice = resp.choices[0].message.content.strip().strip('"')
    return choice if choice in available_keys else None


def generate_and_upload_image(key, description):
    """Generate a new image via OpenAI and upload to S3. Return object key."""
    # Generate image
    gen = openai_client.images.generate(
        prompt=f"Tarot card '{description}', artistic style, high detail",
        size=IMAGE_SIZE,
        n=1
    )
    img_url = gen.data[0].url
    # Download image
    resp = requests.get(img_url)
    resp.raise_for_status()
    data = resp.content
    obj_key = f"{key}.png"
    # Upload to S3
    s3.put_object(Bucket=S3_BUCKET, Key=obj_key, Body=data, ContentType='image/png', ACL='public-read')
    return obj_key


def process_items():
    existing_images = list_existing_images()
    scan_kwargs = {}
    done = False
    start_key = None

    while not done:
        if start_key:
            scan_kwargs['ExclusiveStartKey'] = start_key
        resp = table.scan(**scan_kwargs)
        items = resp.get('Items', [])

        for item in items:
            key = item.get('key')
            if not key:
                continue
            description = item.get('description', key)

            # Choose existing image
            chosen = choose_image_filename(key, description, existing_images)
            if chosen:
                obj_key = chosen
                print(f"Using existing image '{obj_key}' for {key}")
            else:
                # Generate new image and upload
                obj_key = generate_and_upload_image(key, description)
                existing_images.append(obj_key)
                print(f"Generated and uploaded new image '{obj_key}' for {key}")

            image_url = f"https://{S3_BUCKET}.s3.amazonaws.com/{obj_key}"
            # Update DynamoDB
            table.update_item(
                Key={'key': key},
                UpdateExpression='SET image_url = :url',
                ExpressionAttributeValues={':url': image_url}
            )

        start_key = resp.get('LastEvaluatedKey')
        done = start_key is None


def main():
    print("Starting image population and generation...")
    process_items()
    print("Done.")


if __name__ == '__main__':
    main()
