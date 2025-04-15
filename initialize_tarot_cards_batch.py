#!/usr/bin/env python3
"""
Скрипт для инициализации карт Таро в DynamoDB с обработкой пакетами.
"""
import json
import logging
import time
from typing import Dict, List
from dynamo_models import CardModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Размер пакета для загрузки карт
BATCH_SIZE = 10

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

def get_existing_card_ids() -> List[int]:
    """
    Получает список ID карт, которые уже есть в базе данных.
    
    Returns:
        List[int]: Список ID существующих карт
    """
    try:
        existing_ids = []
        for card in CardModel.scan():
            existing_ids.append(card.id)
        logger.info(f"Найдено {len(existing_ids)} существующих карт в базе данных")
        return existing_ids
    except Exception as e:
        logger.error(f"Ошибка при сканировании существующих карт: {e}")
        return []

def initialize_cards():
    """
    Инициализация карт Таро в DynamoDB с обработкой пакетами.
    """
    try:
        # Инициализируем DynamoDB
        init_dynamodb()
        
        # Получаем список существующих карт
        existing_ids = get_existing_card_ids()
        
        # Загружаем карты из файла
        cards = load_tarot_cards()
        if not cards:
            logger.error("Не удалось загрузить карты из файла")
            return
        
        # Добавляем карты в DynamoDB пакетами
        cards_to_add = []
        for i, card in enumerate(cards, 1):
            if i not in existing_ids:
                cards_to_add.append((i, card))
                
        if not cards_to_add:
            logger.info("Все карты уже добавлены в базу данных")
            return
            
        logger.info(f"Необходимо добавить {len(cards_to_add)} карт")
        
        # Разбиваем карты на пакеты
        batches = [cards_to_add[i:i + BATCH_SIZE] for i in range(0, len(cards_to_add), BATCH_SIZE)]
        logger.info(f"Карты разбиты на {len(batches)} пакетов по {BATCH_SIZE} карт")
        
        # Добавляем карты пакетами
        total_added = 0
        for batch_num, batch in enumerate(batches, 1):
            added_in_batch = 0
            logger.info(f"Обработка пакета {batch_num}/{len(batches)}")
            
            for card_id, card_data in batch:
                try:
                    card_model = CardModel(
                        id=card_id,
                        name=card_data["name"],
                        description=card_data.get("description", ""),
                        upright_meaning=card_data.get("upright_meaning", ""),
                        reversed_meaning=card_data.get("reversed_meaning", ""),
                        image_url=card_data.get("image_url")
                    )
                    card_model.save()
                    added_in_batch += 1
                    total_added += 1
                    logger.info(f"Добавлена карта: {card_data['name']} с ID {card_id}")
                except Exception as e:
                    logger.error(f"Ошибка при добавлении карты {card_data.get('name')} с ID {card_id}: {e}")
            
            logger.info(f"Добавлено {added_in_batch} карт в пакете {batch_num}")
            
            # Небольшая пауза между пакетами для уменьшения нагрузки
            if batch_num < len(batches):
                time.sleep(1)
        
        logger.info(f"Всего добавлено {total_added} карт в базу данных")
        
    except Exception as e:
        logger.error(f"Ошибка при инициализации карт: {e}")

if __name__ == "__main__":
    initialize_cards()