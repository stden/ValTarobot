#!/usr/bin/env python3
"""
Скрипт для проверки карт в базе данных.
"""
import logging
from pynamodb.exceptions import DoesNotExist

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Импортируем модели
from dynamo_models import CardModel

def check_cards():
    """
    Проверяет карты в базе данных.
    """
    try:
        # Проверяем существование таблицы
        if not CardModel.exists():
            logger.error("Таблица CardModel не существует!")
            return False
            
        # Получаем все карты
        cards = list(CardModel.scan())
        logger.info(f"Найдено {len(cards)} карт Таро в базе данных")
        
        # Выводим первые 10 карт
        for i, card in enumerate(cards[:10]):
            logger.info(f"{i+1}. ID: {card.id}, Название: {card.name}")
            
        # Проверяем наличие карт Старших Арканов
        major_arcana_count = 0
        for card in cards:
            if 1 <= card.id <= 22:
                major_arcana_count += 1
                
        logger.info(f"Найдено {major_arcana_count} карт Старших Арканов (из 22)")
        
        # Проверяем отдельные карты
        try:
            fool = CardModel.get(1)
            logger.info(f"Карта 'Шут' найдена: {fool.name}")
        except DoesNotExist:
            logger.warning("Карта 'Шут' не найдена в базе данных")
            
        try:
            magician = CardModel.get(2)
            logger.info(f"Карта 'Маг' найдена: {magician.name}")
        except DoesNotExist:
            logger.warning("Карта 'Маг' не найдена в базе данных")
            
        return True
    except Exception as e:
        logger.error(f"Ошибка при проверке карт: {e}")
        return False

if __name__ == "__main__":
    check_cards()