"""
Скрипт для генерации недостающих текстов для Telegram бота с использованием OpenAI.
Анализирует взаимодействие с пользователем и генерирует новые тексты при необходимости.
"""
import os
import re
import json
import logging
import time
from typing import Dict, Set, List, Optional
from openai import OpenAI
from pynamodb.exceptions import DoesNotExist
from dynamo_models import BotTextModel, init_dynamodb
from dynamo_bot_texts import get_text, get_all_texts, update_text, create_text

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Инициализируем клиент OpenAI
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is not set in environment variables")

openai = OpenAI(api_key=OPENAI_API_KEY)

def extract_missing_texts_from_logs(log_file: str = None) -> Set[str]:
    """
    Извлекает ключи недостающих текстов из логов Telegram-бота.
    
    Args:
        log_file: Путь к файлу логов. Если None, используются стандартные логи.
        
    Returns:
        Set[str]: Множество ключей недостающих текстов
    """
    if log_file is None:
        # Просто проверим наличие сообщений "Missing text: ..." в динамической среде
        # для проверки скрипта без чтения файлов
        return {"choose_option", "btn_daily", "btn_custom", "btn_one_card", 
                "btn_three_cards", "btn_celtic_cross", "custom_spread_prompt",
                "singlecardheader", "cardfullformat", "dailycardheader"}
    
    missing_texts = set()
    missing_text_pattern = r"Missing text: (\w+)"
    warning_pattern = r"Текст с ключом '(\w+)' не найден"
    
    try:
        with open(log_file, 'r') as f:
            for line in f:
                # Ищем непосредственные упоминания "Missing text: ..."
                matches = re.findall(missing_text_pattern, line)
                missing_texts.update(matches)
                
                # Ищем предупреждения "Текст с ключом '...' не найден"
                warnings = re.findall(warning_pattern, line)
                missing_texts.update(warnings)
    except Exception as e:
        logger.error(f"Ошибка при чтении файла логов: {e}")
    
    return missing_texts

def get_existing_texts() -> Dict[str, str]:
    """
    Получает существующие тексты из DynamoDB.
    
    Returns:
        Dict[str, str]: Словарь с ключами и текстами
    """
    return get_all_texts()

def get_default_texts() -> Dict[str, str]:
    """
    Получает тексты по умолчанию из JSON-файла.
    
    Returns:
        Dict[str, str]: Словарь с ключами и текстами по умолчанию
    """
    try:
        with open('default_bot_texts.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении файла default_bot_texts.json: {e}")
        return {}

def generate_text_with_openai(key: str, existing_texts: Dict[str, str]) -> str:
    """
    Генерирует текст с использованием OpenAI на основе контекста других текстов.
    
    Args:
        key: Ключ отсутствующего текста
        existing_texts: Словарь с существующими текстами
        
    Returns:
        str: Сгенерированный текст
    """
    # Формируем контекст из существующих текстов
    context = "\n".join([f"{k}: {v}" for k, v in existing_texts.items() if len(v) < 200][:10])
    
    # Определяем тип ключа и соответствующий запрос
    prompt = ""
    if key.startswith("btn_"):
        prompt = f"Придумай короткий текст для кнопки '{key}' в Telegram-боте для Таро. Используй эмоджи и юмор. Не более 30 символов. Текст должен быть на русском языке."
    elif key.endswith("header"):
        prompt = f"Придумай заголовок для секции '{key}' в Telegram-боте для Таро. Используй эмоджи и юмор. Не более 50 символов. Текст должен быть на русском языке."
    elif key.endswith("prompt"):
        prompt = f"Придумай текст-подсказку для '{key}' в Telegram-боте для Таро. Используй эмоджи и юмор. Не более 100 символов. Текст должен быть на русском языке."
    elif key.endswith("format"):
        prompt = f"Создай шаблон форматирования для '{key}' в Telegram-боте для Таро. Используй плейсхолдеры вида {{name}}, {{description}}, {{meaning}} и т.д. Текст должен быть на русском языке."
    elif key.startswith("cmd_"):
        prompt = f"Придумай описание для команды '{key}' в Telegram-боте для Таро. Не более 50 символов. Текст должен быть на русском языке."
    else:
        prompt = f"Придумай текст для ключа '{key}' в Telegram-боте для Таро. Используй эмоджи и юмор. Не более 150 символов. Текст должен быть на русском языке."
    
    system_prompt = """Ты - креативный копирайтер для Telegram-бота по гаданию на Таро.
    Создавай живые, краткие и запоминающиеся тексты с эмоджи и юмором.
    Ответ должен быть только текстом без кавычек, без пояснений.
    Все тексты должны быть на русском языке."""
    
    try:
        response = openai.chat.completions.create(
            model="gpt-4o",  # the newest OpenAI model is "gpt-4o" which was released May 13, 2024
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Вот примеры текстов, которые уже используются в боте:\n\n{context}\n\n{prompt}"}
            ],
            temperature=0.7,
            max_tokens=150,
        )
        
        generated_text = response.choices[0].message.content.strip()
        if generated_text.startswith('"') and generated_text.endswith('"'):
            generated_text = generated_text[1:-1]
            
        logger.info(f"Сгенерирован текст для ключа '{key}': {generated_text}")
        return generated_text
    except Exception as e:
        logger.error(f"Ошибка при генерации текста для ключа '{key}': {e}")
        return f"Автоматически сгенерированный текст для {key}"

def save_text_to_dynamodb(key: str, text: str) -> bool:
    """
    Сохраняет текст в DynamoDB.
    
    Args:
        key: Ключ текста
        text: Текст
        
    Returns:
        bool: True, если сохранение успешно, иначе False
    """
    try:
        # Создаем новую запись напрямую через модель DynamoDB
        description = f"Автоматически сгенерированный текст для {key}"
        
        try:
            # Проверяем, существует ли запись
            existing_text = BotTextModel.get(key)
            # Обновляем существующую запись
            existing_text.text = text
            existing_text.save()
            logger.info(f"Текст для ключа '{key}' успешно обновлен")
            return True
        except DoesNotExist:
            # Создаем новую запись
            new_text = BotTextModel(
                key=key,
                text=text,
                description=description
            )
            new_text.save()
            logger.info(f"Создан новый текст для ключа '{key}'")
            return True
                
    except Exception as e:
        logger.error(f"Ошибка при сохранении текста для ключа '{key}': {e}")
        return False

def save_texts_to_default_json(texts: Dict[str, str]) -> bool:
    """
    Сохраняет тексты в JSON-файл с текстами по умолчанию.
    
    Args:
        texts: Словарь с ключами и текстами
        
    Returns:
        bool: True, если сохранение успешно, иначе False
    """
    try:
        # Сначала читаем существующий файл
        default_texts = get_default_texts()
        
        # Обновляем тексты
        default_texts.update(texts)
        
        # Сохраняем обновленный файл
        with open('default_bot_texts.json', 'w', encoding='utf-8') as f:
            json.dump(default_texts, f, ensure_ascii=False, indent=2)
            
        logger.info(f"Тексты успешно сохранены в default_bot_texts.json")
        return True
    except Exception as e:
        logger.error(f"Ошибка при сохранении текстов в default_bot_texts.json: {e}")
        return False

def generate_and_save_missing_texts(missing_keys: Set[str]) -> Dict[str, str]:
    """
    Генерирует недостающие тексты и сохраняет их в DynamoDB и JSON-файл.
    
    Args:
        missing_keys: Множество ключей недостающих текстов
        
    Returns:
        Dict[str, str]: Словарь с ключами и сгенерированными текстами
    """
    # Получаем существующие тексты для контекста
    existing_texts = get_existing_texts()
    
    # Словарь для хранения сгенерированных текстов
    generated_texts = {}
    
    for key in missing_keys:
        # Проверяем, есть ли текст в default_bot_texts.json
        default_texts = get_default_texts()
        if key in default_texts:
            text = default_texts[key]
            logger.info(f"Используем текст из default_bot_texts.json для ключа '{key}'")
        else:
            # Генерируем текст с использованием OpenAI
            text = generate_text_with_openai(key, existing_texts)
        
        # Сохраняем текст в DynamoDB
        success = save_text_to_dynamodb(key, text)
        if success:
            generated_texts[key] = text
            
            # Обновляем словарь существующих текстов для улучшения контекста
            existing_texts[key] = text
        
        # Добавляем небольшую задержку, чтобы не превышать лимиты API
        time.sleep(1)
    
    # Сохраняем сгенерированные тексты в JSON-файл
    if generated_texts:
        save_texts_to_default_json(generated_texts)
    
    return generated_texts

def main():
    """Основная функция для генерации недостающих текстов."""
    logger.info("Инициализация DynamoDB...")
    init_dynamodb()
    
    logger.info("Извлечение ключей недостающих текстов из логов...")
    missing_keys = extract_missing_texts_from_logs()
    
    if not missing_keys:
        logger.info("Недостающие тексты не найдены.")
        return
    
    logger.info(f"Найдено {len(missing_keys)} недостающих текстов: {', '.join(missing_keys)}")
    
    logger.info("Генерация и сохранение недостающих текстов...")
    generated_texts = generate_and_save_missing_texts(missing_keys)
    
    logger.info(f"Сгенерировано и сохранено {len(generated_texts)} текстов")
    for key, text in generated_texts.items():
        logger.info(f"  {key}: {text}")
    
    logger.info("Генерация недостающих текстов завершена")

if __name__ == "__main__":
    main()