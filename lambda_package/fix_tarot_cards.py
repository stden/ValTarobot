#!/usr/bin/env python3
"""
Скрипт для исправления проблемы с картами Таро в DynamoDB.
Сканирует таблицу, проверяет наличие всех карт и загружает недостающие.
Также добавляет функцию для форсированной перезагрузки всех карт.
"""
import json
import logging
import time
import sys
from typing import Dict, List, Set
import boto3
from botocore.exceptions import ClientError

from dynamo_models import CardModel, init_dynamodb

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Количество карт в полной колоде Таро
EXPECTED_CARD_COUNT = 78

def get_all_cards_from_table() -> List[Dict]:
    """
    Получает все карты из таблицы DynamoDB.
    
    Returns:
        List[Dict]: Список карт из таблицы
    """
    cards = []
    try:
        # Сканируем всю таблицу
        for card in CardModel.scan():
            cards.append({
                'id': card.id,
                'name': card.name,
                'description': card.description,
                'upright_meaning': card.upright_meaning,
                'reversed_meaning': card.reversed_meaning,
                'image_url': card.image_url
            })
        
        logger.info(f"Получено {len(cards)} карт из таблицы DynamoDB")
        return cards
    except Exception as e:
        logger.error(f"Ошибка при сканировании таблицы карт: {e}")
        return []

def load_cards_from_file() -> List[Dict]:
    """
    Загружает карты из JSON файла.
    
    Returns:
        List[Dict]: Список карт из файла
    """
    try:
        with open("tarot_cards.json", "r", encoding="utf-8") as f:
            cards = json.load(f)
        
        logger.info(f"Загружено {len(cards)} карт из файла")
        return cards
    except Exception as e:
        logger.error(f"Ошибка при загрузке карт из файла: {e}")
        return []

def get_missing_cards(db_cards: List[Dict], file_cards: List[Dict]) -> List[Dict]:
    """
    Определяет, какие карты отсутствуют в базе данных.
    
    Args:
        db_cards: Карты из базы данных
        file_cards: Карты из файла
        
    Returns:
        List[Dict]: Список отсутствующих карт
    """
    db_card_ids = {card['id'] for card in db_cards}
    
    missing_cards = []
    for i, card in enumerate(file_cards, 1):
        if i not in db_card_ids:
            missing_cards.append((i, card))
    
    logger.info(f"Найдено {len(missing_cards)} отсутствующих карт")
    return missing_cards

def add_cards_to_table(cards_to_add: List[tuple]) -> int:
    """
    Добавляет карты в таблицу DynamoDB.
    
    Args:
        cards_to_add: Список кортежей (id, card_data)
        
    Returns:
        int: Количество добавленных карт
    """
    added_count = 0
    
    for card_id, card_data in cards_to_add:
        try:
            card = CardModel(
                id=card_id,
                name=card_data["name"],
                description=card_data.get("description", ""),
                upright_meaning=card_data.get("upright_meaning", ""),
                reversed_meaning=card_data.get("reversed_meaning", ""),
                image_url=card_data.get("image_url")
            )
            card.save()
            logger.info(f"Добавлена карта: {card.name} с ID {card.id}")
            added_count += 1
            
            # Небольшая пауза, чтобы не перегружать DynamoDB
            time.sleep(0.1)
        except Exception as e:
            logger.error(f"Ошибка при добавлении карты {card_data.get('name')}: {e}")
    
    return added_count

def fix_cards(force_update: bool = False):
    """
    Исправляет проблему с картами Таро в DynamoDB.
    
    Args:
        force_update: Если True, принудительно обновляет все карты
    """
    # Инициализируем DynamoDB
    init_dynamodb()
    
    # Получаем карты из таблицы
    db_cards = get_all_cards_from_table()
    
    # Загружаем карты из файла
    file_cards = load_cards_from_file()
    
    if not file_cards:
        logger.error("Не удалось загрузить карты из файла. Выход.")
        return
    
    # Если требуется принудительное обновление, удаляем все карты
    if force_update:
        logger.info("Принудительное обновление. Удаление всех карт...")
        for card in db_cards:
            try:
                card_model = CardModel.get(card['id'])
                card_model.delete()
                logger.info(f"Удалена карта: {card['name']} с ID {card['id']}")
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"Ошибка при удалении карты {card['name']}: {e}")
        
        # Получаем пустой список карт
        db_cards = []
    
    # Определяем отсутствующие карты
    missing_cards = get_missing_cards(db_cards, file_cards)
    
    if not missing_cards and not force_update:
        logger.info("Все карты уже добавлены в базу данных")
        return
    
    # Добавляем отсутствующие карты
    added_count = add_cards_to_table(missing_cards)
    
    logger.info(f"Добавлено {added_count} карт")
    
    # Проверяем количество карт в таблице
    final_count = sum(1 for _ in CardModel.scan())
    logger.info(f"Итоговое количество карт в таблице: {final_count}")
    
    if final_count == EXPECTED_CARD_COUNT:
        logger.info("База данных содержит все карты Таро!")
    else:
        logger.warning(f"В базе данных {final_count} карт, ожидалось {EXPECTED_CARD_COUNT}")

if __name__ == "__main__":
    # Проверяем наличие флага --force
    force_update = "--force" in sys.argv
    
    fix_cards(force_update)
    
    logger.info("Завершено.")