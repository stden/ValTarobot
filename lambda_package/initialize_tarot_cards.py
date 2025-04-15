#!/usr/bin/env python3
"""
Скрипт для инициализации карт Таро в DynamoDB.
"""
import json
import logging
from typing import Dict, List
from dynamo_models import CardModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_tarot_cards() -> List[Dict]:
    """
    Загрузка данных о картах Таро из JSON-файла.
    
    Returns:
        list: Список словарей с данными о картах
    """
    try:
        with open("tarot_cards.json", "r", encoding="utf-8") as f:
            cards = json.load(f)
        logger.info(f"Загружено {len(cards)} карт из файла")
        return cards
    except Exception as e:
        logger.error(f"Ошибка при загрузке файла с картами: {e}")
        return []

def initialize_cards():
    """
    Инициализация карт Таро в DynamoDB.
    """
    try:
        # Инициализируем DynamoDB
        init_dynamodb()
        
        # Проверяем, есть ли карты в таблице
        try:
            count = CardModel.count()
            if count > 0:
                logger.info(f"В базе данных уже есть {count} карт")
                return
        except Exception as e:
            logger.error(f"Ошибка при подсчете карт: {e}")
        
        # Загружаем карты из файла
        cards = load_tarot_cards()
        if not cards:
            logger.error("Не удалось загрузить карты из файла")
            return
        
        # Добавляем карты в DynamoDB
        added_count = 0
        for i, card in enumerate(cards, 1):
            try:
                # Добавляем ID для карты (начиная с 1)
                card_model = CardModel(
                    id=i,
                    name=card["name"],
                    description=card.get("description", ""),
                    upright_meaning=card.get("upright_meaning", ""),
                    reversed_meaning=card.get("reversed_meaning", ""),
                    image_url=card.get("image_url")
                )
                card_model.save()
                added_count += 1
                logger.info(f"Добавлена карта: {card['name']} с ID {i}")
            except Exception as e:
                logger.error(f"Ошибка при добавлении карты {card.get('name')}: {e}")
        
        logger.info(f"Добавлено {added_count} карт в базу данных")
    except Exception as e:
        logger.error(f"Ошибка при инициализации карт: {e}")

if __name__ == "__main__":
    initialize_cards()