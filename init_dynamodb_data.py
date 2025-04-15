#!/usr/bin/env python3
"""
Скрипт для инициализации данных в DynamoDB:
1. Создает все необходимые таблицы
2. Загружает карты Таро
3. Добавляет недостающие тексты бота
4. Обновляет описания текстов бота
"""
import argparse
import json
import logging
import os
import sys
import time
import boto3
from botocore.exceptions import ClientError

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Импортируем нужные модули
try:
    from dynamo_models import CardModel, UserModel, ReadingModel, BotTextModel, OpenAIPromptModel
    from dynamo_bot_texts import load_default_texts
    from add_missing_bot_texts import add_missing_texts, MISSING_TEXTS
    from update_bot_text_descriptions import update_text_descriptions, BOT_TEXT_DESCRIPTIONS
except ImportError as e:
    logger.error(f"Ошибка импорта: {e}")
    logger.error("Убедитесь, что скрипт запускается из корневой директории проекта")
    sys.exit(1)

def create_tables():
    """Создает все необходимые таблицы в DynamoDB."""
    logger.info("Создание таблиц в DynamoDB...")
    
    tables = [
        CardModel,
        UserModel,
        ReadingModel,
        BotTextModel,
        OpenAIPromptModel
    ]
    
    created_count = 0
    for table in tables:
        table_name = table.Meta.table_name
        try:
            if not table.exists():
                logger.info(f"Создание таблицы: {table_name}")
                table.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
                created_count += 1
                # Небольшая пауза после создания каждой таблицы
                time.sleep(2)
            else:
                logger.info(f"Таблица {table_name} уже существует")
        except Exception as e:
            logger.error(f"Ошибка при создании таблицы {table_name}: {e}")
    
    logger.info(f"Создано таблиц: {created_count}")
    return created_count

def load_tarot_cards():
    """Загружает карты Таро из JSON-файла."""
    logger.info("Загрузка карт Таро...")
    
    # Проверяем, есть ли уже карты в базе данных
    try:
        existing_cards = list(CardModel.scan(limit=1))
        if existing_cards:
            logger.info(f"Карты Таро уже загружены в базу данных ({len(existing_cards)} шт.)")
            return True
    except Exception as e:
        logger.error(f"Ошибка при проверке существующих карт: {e}")
    
    # Загружаем карты из файла
    try:
        if not os.path.exists("tarot_cards.json"):
            logger.error("Файл tarot_cards.json не найден")
            return False
        
        with open("tarot_cards.json", "r", encoding="utf-8") as f:
            cards_data = json.load(f)
        
        # Загружаем карты в базу данных
        for card_data in cards_data:
            try:
                card = CardModel(
                    name=card_data.get("name"),
                    arcana=card_data.get("arcana"),
                    suit=card_data.get("suit"),
                    number=card_data.get("number"),
                    img_file=card_data.get("img_file"),
                    keywords=card_data.get("keywords", []),
                    meaning_up=card_data.get("meaning_up", ""),
                    meaning_rev=card_data.get("meaning_rev", "")
                )
                card.save()
                logger.info(f"Добавлена карта: {card.name}")
            except Exception as e:
                logger.error(f"Ошибка при добавлении карты {card_data.get('name')}: {e}")
        
        logger.info(f"Загружено карт Таро: {len(cards_data)}")
        return True
    
    except Exception as e:
        logger.error(f"Ошибка при загрузке карт Таро: {e}")
        return False

def load_bot_texts():
    """Загружает тексты бота из файла по умолчанию."""
    logger.info("Загрузка текстов бота...")
    
    # Проверяем, есть ли уже тексты в базе данных
    try:
        existing_texts = list(BotTextModel.scan(limit=1))
        if existing_texts:
            logger.info(f"Тексты бота уже загружены в базу данных")
            return True
    except Exception as e:
        logger.error(f"Ошибка при проверке существующих текстов: {e}")
    
    # Загружаем тексты из файла по умолчанию
    try:
        default_texts = load_default_texts()
        if not default_texts:
            logger.error("Не удалось загрузить тексты по умолчанию")
            return False
        
        # Загружаем тексты в базу данных
        count = 0
        for key, text in default_texts.items():
            try:
                # Если есть описание для ключа, используем его
                description = BOT_TEXT_DESCRIPTIONS.get(key, "")
                
                bot_text = BotTextModel(
                    key=key,
                    text=text,
                    description=description
                )
                bot_text.save()
                count += 1
            except Exception as e:
                logger.error(f"Ошибка при добавлении текста '{key}': {e}")
        
        logger.info(f"Загружено текстов бота: {count}")
        return True
    
    except Exception as e:
        logger.error(f"Ошибка при загрузке текстов бота: {e}")
        return False

def check_missing_texts():
    """Проверяет и добавляет недостающие тексты."""
    logger.info("Проверка недостающих текстов...")
    
    try:
        # Получаем все существующие ключи
        existing_keys = [text.key for text in BotTextModel.scan()]
        
        # Проверяем и добавляем недостающие тексты
        added_count = 0
        for key, text in MISSING_TEXTS.items():
            if key not in existing_keys:
                try:
                    # Если есть описание для ключа, используем его
                    description = BOT_TEXT_DESCRIPTIONS.get(key, "")
                    
                    bot_text = BotTextModel(
                        key=key,
                        text=text,
                        description=description
                    )
                    bot_text.save()
                    logger.info(f"Добавлен недостающий текст: {key}")
                    added_count += 1
                except Exception as e:
                    logger.error(f"Ошибка при добавлении текста '{key}': {e}")
        
        if added_count > 0:
            logger.info(f"Добавлено недостающих текстов: {added_count}")
        else:
            logger.info("Недостающих текстов не обнаружено")
        
        return True
    
    except Exception as e:
        logger.error(f"Ошибка при проверке недостающих текстов: {e}")
        return False

def update_descriptions():
    """Обновляет описания для текстов бота."""
    logger.info("Обновление описаний текстов бота...")
    
    try:
        # Получаем все тексты
        all_texts = list(BotTextModel.scan())
        
        # Обновляем описания
        updated_count = 0
        for text in all_texts:
            key = text.key
            if key in BOT_TEXT_DESCRIPTIONS:
                description = BOT_TEXT_DESCRIPTIONS[key]
                
                # Если описание уже установлено и совпадает, пропускаем
                if text.description == description:
                    continue
                
                # Обновляем описание
                text.description = description
                text.save()
                logger.info(f"Обновлено описание для ключа '{key}'")
                updated_count += 1
        
        if updated_count > 0:
            logger.info(f"Обновлено описаний: {updated_count}")
        else:
            logger.info("Все описания уже актуальны")
        
        return True
    
    except Exception as e:
        logger.error(f"Ошибка при обновлении описаний: {e}")
        return False

def create_sample_prompts():
    """Создает образцы OpenAI промптов."""
    logger.info("Создание образцов OpenAI промптов...")
    
    # Проверяем, есть ли уже промпты в базе данных
    try:
        existing_prompts = list(OpenAIPromptModel.scan(limit=1))
        if existing_prompts:
            logger.info(f"OpenAI промпты уже загружены в базу данных")
            return True
    except Exception as e:
        logger.error(f"Ошибка при проверке существующих промптов: {e}")
    
    # Образцы промптов
    sample_prompts = [
        {
            "key": "daily_card",
            "system_prompt": "Ты - опытный таролог с глубоким пониманием символики карт Таро. Твоя задача - дать трактовку карты дня. Используй мудрость, юмор и эмпатию в своих интерпретациях. Объясни значение карты и дай совет на день.",
            "user_prompt_template": "Пользователь получил карту дня: {card_name} ({position}). Значение карты: {meaning}. Дай персонализированную трактовку этой карты как карты дня и совет, сохраняя дружелюбный тон с небольшой долей юмора. Используй эмодзи для оживления текста.",
            "description": "Промпт для интерпретации карты дня"
        },
        {
            "key": "single_card_reading",
            "system_prompt": "Ты - профессиональный таролог с многолетним опытом. Твоя задача - интерпретировать одну карту Таро в контексте заданного вопроса. Будь мудрым, проницательным и немного загадочным.",
            "user_prompt_template": "Вопрос пользователя: \"{question}\". Выпала карта: {card_name} ({position}). Значение карты: {meaning}. Дай подробную интерпретацию этой карты в контексте вопроса. Включи общее значение карты, как она отвечает на вопрос и совет. Используй эмодзи для выделения ключевых моментов.",
            "description": "Промпт для интерпретации одной карты в контексте вопроса"
        },
        {
            "key": "three_card_reading",
            "system_prompt": "Ты - опытный таролог с глубоким пониманием значений карт Таро. Твоя задача - интерпретировать расклад из трёх карт (прошлое, настоящее, будущее) в контексте заданного вопроса.",
            "user_prompt_template": "Вопрос пользователя: \"{question}\". Выпали карты: \n1. Прошлое: {card1_name} ({card1_position}) - {card1_meaning}\n2. Настоящее: {card2_name} ({card2_position}) - {card2_meaning}\n3. Будущее: {card3_name} ({card3_position}) - {card3_meaning}\n\nДай подробную интерпретацию этого расклада. Начни с общего обзора, затем раскрой значение каждой карты в соответствующей позиции, и закончи общим выводом и советом. Используй эмодзи для структурирования текста.",
            "description": "Промпт для интерпретации расклада из трёх карт (прошлое, настоящее, будущее)"
        },
        {
            "key": "complex_questions",
            "system_prompt": "Ты - опытный психолог-таролог. Твоя задача - проанализировать описание ситуации и сформулировать 3-5 глубоких аналитических вопросов для расклада Таро.",
            "user_prompt_template": "Анализируемая ситуация: \"{situation}\". На основе этого описания сформулируй 3-5 глубоких аналитических вопросов для расклада Таро. Вопросы должны быть конкретными, направленными на разные аспекты ситуации, и позволять получить максимально полезное понимание через карты. Используй форматирование для удобства чтения.",
            "description": "Промпт для формирования вопросов в комплексном раскладе"
        },
        {
            "key": "complex_reading",
            "system_prompt": "Ты - опытный таролог-аналитик с глубоким пониманием психологии и символики Таро. Твоя задача - дать глубокую интерпретацию комплексного расклада по нескольким вопросам.",
            "user_prompt_template": "Ситуация: \"{situation}\"\n\nВопросы и карты:\n{questions_and_cards}\n\nПроведи глубокий анализ ситуации на основе выпавших карт. Структурируй ответ по вопросам, объясни значение каждой карты в контексте вопроса, и в конце дай общее заключение и рекомендации. Используй эмодзи и форматирование для улучшения восприятия текста.",
            "description": "Промпт для интерпретации комплексного расклада по нескольким вопросам"
        }
    ]
    
    # Добавляем промпты в базу данных
    added_count = 0
    for prompt_data in sample_prompts:
        try:
            prompt = OpenAIPromptModel(
                key=prompt_data.get("key"),
                system_prompt=prompt_data.get("system_prompt"),
                user_prompt_template=prompt_data.get("user_prompt_template"),
                description=prompt_data.get("description", "")
            )
            prompt.save()
            logger.info(f"Добавлен промпт: {prompt.key}")
            added_count += 1
        except Exception as e:
            logger.error(f"Ошибка при добавлении промпта '{prompt_data.get('key')}': {e}")
    
    logger.info(f"Добавлено промптов: {added_count}")
    return True

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Инициализация данных в DynamoDB')
    parser.add_argument('--tables', action='store_true', help='Создать только таблицы')
    parser.add_argument('--cards', action='store_true', help='Загрузить только карты Таро')
    parser.add_argument('--texts', action='store_true', help='Загрузить только тексты бота')
    parser.add_argument('--missing', action='store_true', help='Добавить только недостающие тексты')
    parser.add_argument('--descriptions', action='store_true', help='Обновить только описания')
    parser.add_argument('--prompts', action='store_true', help='Создать только образцы промптов')
    parser.add_argument('--all', action='store_true', help='Выполнить все действия (по умолчанию)')
    
    args = parser.parse_args()
    
    # Если не указан ни один флаг, выполняем все действия
    if not (args.tables or args.cards or args.texts or args.missing or args.descriptions or args.prompts):
        args.all = True
    
    # Создаем таблицы
    if args.tables or args.all:
        create_tables()
    
    # Загружаем карты Таро
    if args.cards or args.all:
        load_tarot_cards()
    
    # Загружаем тексты бота
    if args.texts or args.all:
        load_bot_texts()
    
    # Добавляем недостающие тексты
    if args.missing or args.all:
        check_missing_texts()
    
    # Обновляем описания
    if args.descriptions or args.all:
        update_descriptions()
    
    # Создаем образцы промптов
    if args.prompts or args.all:
        create_sample_prompts()
    
    logger.info("Инициализация данных завершена")

if __name__ == "__main__":
    main()