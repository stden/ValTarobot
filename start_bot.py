#!/usr/bin/env python3
"""
Скрипт для запуска Telegram-бота отдельно от веб-приложения.
"""
import logging
from bot import run_bot

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """Запуск только Telegram-бота без веб-интерфейса."""
    logger.info("Starting Tarot Reading Bot...")
    run_bot(force=True)

if __name__ == "__main__":
    main()
