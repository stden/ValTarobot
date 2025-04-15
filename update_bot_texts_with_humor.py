#!/usr/bin/env python3
"""
Скрипт для обновления текстов бота с добавлением юмора, сарказма и эмоджи.
"""
import logging
import os
import random
import re
from db import init_db, get_db_session
from bot_texts import get_all_texts, update_text
from gpt_handler import generate_response

# Настраиваем логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Эмоджи для различных категорий
EMOJI_HAPPY = ["😂", "😆", "🤣", "😅", "😁", "😄", "😃", "😀", "😊", "😉", "🙃", "🤪"]
EMOJI_MAGICAL = ["✨", "💫", "🌟", "⭐", "🔮", "🧿", "🧙‍♀️", "🧙‍♂️", "🪄", "🎭", "🎯", "🎪"]
EMOJI_TAROT = ["🃏", "🎴", "♠️", "♥️", "♦️", "♣️", "👁️", "🔍", "👀", "🧠", "💭", "💫"]
EMOJI_MYSTICAL = ["🌙", "🌠", "🌌", "🪐", "☄️", "🌈", "⚡", "🔥", "💧", "🌪️", "🌊", "🏔️"]
ALL_EMOJI = EMOJI_HAPPY + EMOJI_MAGICAL + EMOJI_TAROT + EMOJI_MYSTICAL

# Юмористические фразы для добавления к текстам
HUMOR_PHRASES = [
    " (шутка!)",
    " (ну, почти...)",
    " (не верите? а зря!)",
    " (звучит загадочно, правда?)",
    " (как в том анекдоте!)",
    " (и это не просто слова!)",
    " (магия, не иначе!)",
    " (карты не врут... обычно)",
    " (Вселенная знает, что делает... наверное)",
    " (гороскопы нервно курят в сторонке!)",
    " (даже скептики поверят!)",
    " (или это просто совпадение?)",
    " (а может, просто показалось?)",
    " (но это не точно)",
    " (хотя, кто знает...)"
]

def add_emoji_to_text(text, count=2):
    """
    Добавляет случайные эмоджи в текст.
    
    Args:
        text (str): Исходный текст
        count (int): Количество эмоджи для добавления
        
    Returns:
        str: Текст с добавленными эмоджи
    """
    emoji_list = random.sample(ALL_EMOJI, min(count, len(ALL_EMOJI)))
    
    # Добавляем эмоджи в разные места текста
    if random.choice([True, False]):
        # В начало
        text = f"{' '.join(emoji_list)} {text}"
    else:
        # В конец
        text = f"{text} {' '.join(emoji_list)}"
        
    return text

def add_humor_to_text(text):
    """
    Добавляет юмористическую фразу к тексту.
    
    Args:
        text (str): Исходный текст
        
    Returns:
        str: Текст с добавленным юмором
    """
    humor_phrase = random.choice(HUMOR_PHRASES)
    
    # Добавляем юмор в конец предложения
    sentences = re.split(r'(?<=[.!?])\s+', text)
    if sentences:
        # Выбираем случайное предложение для добавления юмора
        index = random.randint(0, len(sentences) - 1)
        sentences[index] = sentences[index].rstrip('.!?') + humor_phrase
        
        # Собираем текст обратно
        text = ' '.join(sentences)
    else:
        # Если не удалось разбить на предложения, просто добавляем в конец
        text += humor_phrase
        
    return text

def generate_humorous_text_with_openai(original_text, key):
    """
    Использует OpenAI для генерации юмористического текста.
    
    Args:
        original_text (str): Исходный текст
        key (str): Ключ текста для контекста
        
    Returns:
        str: Обновленный текст с юмором и эмоджи
    """
    prompt = f"""
    Переделай этот текст из Telegram бота для гадания на Таро, 
    добавив юмор, сарказм и эмоджи. Сохрани основной смысл, 
    но сделай его более забавным и неформальным. Обязательно используй эмоджи.
    
    Ключ текста: {key}
    Оригинальный текст: {original_text}
    
    Пример стиля:
    Вместо "Ваша ежедневная карта Таро" напиши что-то вроде 
    "Вуаля! 🎭 Ваша ежедневная карта Таро готова удивить (или напугать) вас! 😅"
    """
    
    try:
        response = generate_response(prompt)
        # Убираем кавычки, если они есть в ответе
        response = response.strip('"\'')
        return response
    except Exception as e:
        logger.error(f"Ошибка при генерации текста с помощью OpenAI: {e}")
        # Если генерация не удалась, используем простое добавление юмора и эмоджи
        text = add_emoji_to_text(original_text)
        text = add_humor_to_text(text)
        return text

def update_all_texts_with_humor():
    """
    Обновляет все тексты бота, добавляя юмор, сарказм и эмоджи.
    """
    logger.info("Запуск обновления текстов бота с юмором и эмоджи...")
    
    # Инициализируем базу данных
    init_db()
    
    # Получаем все тексты
    with get_db_session() as session:
        texts = get_all_texts(session)
        total_texts = len(texts)
        updated_count = 0
        
        # Проходим по каждому тексту
        for key, original_text in texts.items():
            logger.info(f"Обработка текста с ключом '{key}'...")
            
            try:
                # Проверяем, есть ли уже эмоджи в тексте
                if any(emoji in original_text for emoji in ALL_EMOJI):
                    logger.info(f"Текст с ключом '{key}' уже содержит эмоджи, пропускаем.")
                    continue
                
                # Используем OpenAI для генерации забавного текста
                updated_text = generate_humorous_text_with_openai(original_text, key)
                
                # Если по какой-то причине текст не изменился, добавляем юмор и эмоджи вручную
                if updated_text == original_text:
                    updated_text = add_emoji_to_text(original_text)
                    updated_text = add_humor_to_text(updated_text)
                
                # Обновляем текст в базе данных
                success = update_text(session, key, updated_text)
                
                if success:
                    updated_count += 1
                    logger.info(f"Текст успешно обновлен: '{original_text}' -> '{updated_text}'")
                else:
                    logger.warning(f"Не удалось обновить текст с ключом '{key}'")
            
            except Exception as e:
                logger.error(f"Ошибка при обновлении текста с ключом '{key}': {e}")
        
        logger.info(f"Обновление завершено. Обновлено {updated_count} из {total_texts} текстов.")

if __name__ == "__main__":
    update_all_texts_with_humor()