#!/usr/bin/env python3
"""
Скрипт для настройки webhook для Telegram бота.
Используется при деплое на AWS Lambda или другие serverless платформы.
"""

import os
import sys
import logging
import requests
import argparse
from urllib.parse import urljoin

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Setup webhook for Telegram bot")
    parser.add_argument(
        "--token", 
        dest="bot_token",
        help="Telegram bot token (can also set TELEGRAM_TOKEN env var)"
    )
    parser.add_argument(
        "--url", 
        dest="webhook_url",
        help="Webhook URL (e.g., https://example.com/your-endpoint)"
    )
    parser.add_argument(
        "--delete", 
        action="store_true",
        help="Delete webhook instead of setting it"
    )
    parser.add_argument(
        "--info", 
        action="store_true",
        help="Get webhook info"
    )

    return parser.parse_args()

def get_webhook_info(bot_token):
    """Get current webhook info."""
    url = f"https://api.telegram.org/bot{bot_token}/getWebhookInfo"
    try:
        response = requests.get(url, timeout=10)  # Add 10 second timeout
        if response.status_code == 200:
            result = response.json()
            if result.get("ok"):
                return result.get("result", {})
            else:
                logger.error(f"API error: {result.get('description')}")
                return None
        else:
            logger.error(f"HTTP error: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        logger.error(f"Error getting webhook info: {e}")
        return None

def print_webhook_info(info):
    """Print webhook info in a readable format."""
    if not info:
        logger.info("No webhook info available.")
        return

    logger.info("=== Webhook Info ===")
    logger.info(f"URL: {info.get('url', 'Not set')}")
    logger.info(f"Has custom certificate: {info.get('has_custom_certificate', False)}")
    logger.info(f"Pending update count: {info.get('pending_update_count', 0)}")
    logger.info(f"Max connections: {info.get('max_connections', 40)}")
    logger.info(f"IP address: {info.get('ip_address', 'Not available')}")

    last_error_date = info.get('last_error_date')
    last_error_message = info.get('last_error_message')
    if last_error_date and last_error_message:
        import datetime
        error_time = datetime.datetime.fromtimestamp(last_error_date).strftime('%Y-%m-%d %H:%M:%S')
        logger.info(f"Last error: {error_time} - {last_error_message}")

    logger.info("===================")

def set_webhook(bot_token, webhook_url):
    """Set webhook for the bot."""
    url = f"https://api.telegram.org/bot{bot_token}/setWebhook"
    data = {
        "url": webhook_url,
        "max_connections": 40,
        "allowed_updates": ["message", "callback_query", "inline_query"],
    }

    try:
        response = requests.post(url, json=data, timeout=10)  # Add 10 second timeout
        if response.status_code == 200:
            result = response.json()
            if result.get("ok"):
                logger.info(f"Webhook successfully set to: {webhook_url}")
                return True
            else:
                logger.error(f"API error: {result.get('description')}")
                return False
        else:
            logger.error(f"HTTP error: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        logger.error(f"Error setting webhook: {e}")
        return False

def delete_webhook(bot_token):
    """Delete webhook for the bot."""
    url = f"https://api.telegram.org/bot{bot_token}/deleteWebhook"
    data = {"drop_pending_updates": True}

    try:
        response = requests.post(url, json=data, timeout=10)  # Add 10 second timeout
        if response.status_code == 200:
            result = response.json()
            if result.get("ok"):
                logger.info("Webhook successfully deleted")
                return True
            else:
                logger.error(f"API error: {result.get('description')}")
                return False
        else:
            logger.error(f"HTTP error: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        logger.error(f"Error deleting webhook: {e}")
        return False

def main():
    """Main function."""
    args = parse_args()

    # Get bot token from args or environment
    bot_token = args.bot_token or os.environ.get("TELEGRAM_TOKEN")
    if not bot_token:
        logger.error("No bot token provided. Use --token or set TELEGRAM_TOKEN environment variable.")
        return 1

    # Get webhook info
    if args.info:
        info = get_webhook_info(bot_token)
        print_webhook_info(info)
        return 0

    # Delete webhook
    if args.delete:
        if delete_webhook(bot_token):
            return 0
        else:
            return 1

    # Set webhook
    webhook_url = args.webhook_url
    if not webhook_url:
        logger.error("No webhook URL provided. Use --url option.")
        return 1

    # Validate URL
    if not webhook_url.startswith("https://"):
        logger.error("Webhook URL must start with https://")
        return 1

    if set_webhook(bot_token, webhook_url):
        # Display the webhook info after setting it
        info = get_webhook_info(bot_token)
        print_webhook_info(info)
        return 0
    else:
        return 1

if __name__ == "__main__":
    sys.exit(main())
