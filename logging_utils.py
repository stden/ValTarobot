import logging

import requests

logger = logging.getLogger(__name__)

def log_tg(text: str):
    print(f"{text}")  # Печатаем в консоль для отладки
    try:
        # https://t.me/T1000Logs_bot
        bot_token = '7874618378:AAF_CTIj9cw76HFkENG3vte7homnbpH5rPI'
        response = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            data={'chat_id': 7098803, 'text': text, 'parse_mode': 'HTML'},
            timeout=10  # Add timeout to prevent hanging
        )
        if response.status_code != 200:
            logger.error(f"Failed to send error message to Telegram: {response.status_code} - {response.text}")
    except Exception as e:
        logger.error(f"Error sending message to Telegram: {str(e)}")
