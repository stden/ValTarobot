#!/usr/bin/env python3
"""
Скрипт для запуска Telegram-бота отдельно от веб-приложения.
"""
import asyncio
from logging_config import logger

from bot import run_bot


def main():
    """Запуск только Telegram-бота без веб-интерфейса."""
    logger.info("Starting Tarot Reading Bot...")
    asyncio.run(run_bot(force=True))


if __name__ == "__main__":
    main()
