"""
Модуль для работы с текстами бота, хранящимися в базе данных.
Все тексты бота хранятся в базе данных и могут быть изменены через 
административный интерфейс.
"""

import os
import json
import logging
from sqlalchemy.orm import Session
from models import BotText

logger = logging.getLogger(__name__)

# Значения по умолчанию для текстов при первичной инициализации
DEFAULT_BOT_TEXTS_FILE = os.path.join(os.path.dirname(__file__), 'default_bot_texts.json')

def load_default_texts():
    """
    Загружает тексты по умолчанию из JSON-файла.
    Создает файл, если он не существует.
    
    Returns:
        dict: Словарь с текстами по умолчанию
    """
    default_texts = {
        # Команды и приветствия
        "start_greeting": "Привет, {user_first_name}! Добро пожаловать в бот для гадания на Таро.\n\nЯ могу помочь вам получить предсказания с помощью карт Таро.",
        "choose_option": "Выберите опцию:",
        "help_text": """🔮 *Помощь по боту гадания на Таро* 🔮

*Доступные команды:*
/start - Запустить бота и получить главное меню
/help - Показать это сообщение с помощью
/daily - Получить ежедневное гадание на одной карте
/history - Просмотреть историю ваших гаданий

*О гадании на Таро:*
Карты Таро используются для предсказаний и могут дать руководство и понимание различных аспектов жизни.

*Типы гаданий:*
- *Ежедневное гадание:* Одна карта для ежедневного руководства (доступно раз в 24 часа)
- *Расклад из трех карт:* Прошлое, Настоящее, Будущее
- *Кельтский крест:* Комплексный расклад из 10 карт для глубокого понимания

*Ориентация карт:*
Карты могут появляться в прямом или перевернутом положении, что меняет их значение и интерпретацию.

Помните, что гадания на Таро предназначены для развлечения и размышления.""",
        
        # Кнопки меню
        "btn_ask_question": "❓ Задать вопрос",
        "btn_history": "📜 История раскладов",
        "btn_subscription": "💳 Оплатить/посмотреть подписки",
        "btn_daily": "🔮 Ежедневное гадание",
        "btn_custom": "🃏 Индивидуальное гадание",
        "btn_one_card": "Одна карта",
        "btn_three_cards": "Три карты (Прошлое-Настоящее-Будущее)",
        "btn_celtic_cross": "Кельтский крест (10 карт)",
        
        # Сообщения о гаданиях
        "daily_unavailable": "Вы уже сделали ежедневное гадание сегодня.\n\nСледующее гадание будет доступно через: *{time_until}*",
        "getting_daily": "Получаю вашу ежедневную карту...",
        "daily_card_header": "🔮 *Ваша ежедневная карта Таро* 🔮\n\n",
        "custom_spread_prompt": "Выберите расклад Таро:",
        "preparing_reading": "Подготавливаю ваше гадание на {layout_name}...",
        "single_card_header": "🔮 *Ваше гадание на одной карте* 🔮\n\n",
        "three_card_header": "🔮 *Ваше гадание Прошлое-Настоящее-Будущее* 🔮\n\n",
        "celtic_cross_header": "🔮 *Ваш расклад Кельтский крест* 🔮\n\n",
        "celtic_cross_note": "Это сложный расклад из 10 карт, который даёт глубокое понимание ситуации.\n\n",
        "celtic_cross_footer": "\nДля детальной интерпретации этого сложного расклада, подумайте о том, как эти карты взаимодействуют друг с другом.",
        
        # Форматы карт
        "card_position_format": "*{position}: {name}* ({orientation})\n",
        "card_meaning_format": "{meaning}\n\n",
        "card_full_format": "*{name}* ({orientation})\n\n{description}\n\n*Значение*: {meaning}",
        "upright": "Прямое положение",
        "reversed": "Перевёрнутое положение",
        
        # История
        "history_empty": "У вас ещё нет гаданий. Используйте /start чтобы начать.",
        "history_header": "🔮 *Ваша история гаданий* 🔮\n\n",
        "layout_single": "Одна карта",
        "layout_three": "Прошлое-Настоящее-Будущее",
        "layout_celtic": "Кельтский крест",
        "history_entry_format": "{num}. {layout} гадание от {date}\n",
        
        # Команды бота
        "cmd_start": "Запустить бота",
        "cmd_help": "Вывести справку",
        "cmd_daily": "Ежедневное гадание",
        "cmd_history": "История гаданий",
        
        # Системные сообщения
        "error_db": "Произошла ошибка при работе с базой данных. Пожалуйста, попробуйте позже.",
        "error_invalid_layout": "Неверный тип расклада.",
        "error_general": "Произошла ошибка. Пожалуйста, попробуйте позже.",
        "error_bot_init": "Ошибка при инициализации бота: {error}",
        "bot_initialized": "Инициализация бота завершена",
        
        # OpenAI сообщения
        "openai_error": "Не могу получить ответ от оракула в данный момент. Пожалуйста, попробуйте позже.",
        "openai_reading_error": "Возникла проблема с интерпретацией расклада. Пожалуйста, попробуйте еще раз позже.",
        "openai_thinking": "Размышляю над вашим вопросом... 🔮",
        "openai_question_prompt": "Задайте свой вопрос для гадания...",
        "openai_daily_enhanced": "🔮 *Ваша ежедневная карта с расширенной интерпретацией* 🔮\n\n"
    }
    
    # Сохраняем значения по умолчанию в файл, если его нет
    if not os.path.exists(DEFAULT_BOT_TEXTS_FILE):
        try:
            with open(DEFAULT_BOT_TEXTS_FILE, 'w', encoding='utf-8') as f:
                json.dump(default_texts, f, ensure_ascii=False, indent=2)
            logger.info(f"Создан файл с текстами по умолчанию: {DEFAULT_BOT_TEXTS_FILE}")
        except Exception as e:
            logger.warning(f"Не удалось создать файл с текстами по умолчанию: {e}")
    
    # Если файл существует, читаем из него
    else:
        try:
            with open(DEFAULT_BOT_TEXTS_FILE, 'r', encoding='utf-8') as f:
                default_texts = json.load(f)
            logger.info(f"Загружены тексты по умолчанию из файла: {DEFAULT_BOT_TEXTS_FILE}")
        except Exception as e:
            logger.warning(f"Ошибка при чтении файла с текстами по умолчанию: {e}")
    
    return default_texts

def populate_bot_texts(session: Session):
    """
    Заполняет базу данных текстами бота.
    
    Args:
        session: SQLAlchemy сессия базы данных
    """
    from sqlalchemy.exc import IntegrityError
    
    # Загружаем тексты по умолчанию
    default_texts = load_default_texts()
    
    for key, text in default_texts.items():
        # Проверяем, существует ли запись
        existing_text = session.query(BotText).filter_by(key=key).first()
        if not existing_text:
            bot_text = BotText(
                key=key,
                text=text,
                description=f"Текст для ключа {key}"
            )
            session.add(bot_text)
            logger.debug(f"Добавлен новый текст с ключом: {key}")
    
    try:
        session.commit()
        logger.info("Тексты бота успешно добавлены в базу данных")
    except IntegrityError as e:
        session.rollback()
        logger.error(f"Ошибка при заполнении текстов бота: {e}")

def get_text(session: Session, key: str, **kwargs):
    """
    Получает текст из базы данных по ключу и форматирует его при необходимости.
    
    Args:
        session: SQLAlchemy сессия базы данных
        key: Ключ текста
        **kwargs: Аргументы для форматирования строки
        
    Returns:
        str: Отформатированный текст
    """
    text_obj = session.query(BotText).filter_by(key=key).first()
    
    if not text_obj:
        # Возвращаем ключ, если текст не найден
        logger.warning(f"Текст не найден для ключа: {key}")
        return f"[текст не найден: {key}]"
    
    try:
        return text_obj.text.format(**kwargs) if kwargs else text_obj.text
    except KeyError as e:
        # В случае ошибки форматирования
        logger.error(f"Ошибка форматирования для ключа '{key}': {e}")
        return f"[ошибка форматирования '{key}': {e}]"

def get_all_texts(session: Session):
    """
    Получает все тексты из базы данных.
    
    Args:
        session: SQLAlchemy сессия базы данных
        
    Returns:
        dict: Словарь с ключами и текстами
    """
    try:
        texts = session.query(BotText).all()
        return {text.key: text.text for text in texts}
    except Exception as e:
        logger.error(f"Ошибка при получении всех текстов: {e}")
        return {}

def update_text(session: Session, key: str, new_text: str):
    """
    Обновляет текст в базе данных.
    
    Args:
        session: SQLAlchemy сессия базы данных
        key: Ключ текста
        new_text: Новый текст
        
    Returns:
        bool: True, если обновление успешно, иначе False
    """
    try:
        text_obj = session.query(BotText).filter_by(key=key).first()
        if not text_obj:
            logger.warning(f"Текст для обновления не найден: {key}")
            return False
        
        text_obj.text = new_text
        session.commit()
        logger.info(f"Текст обновлен для ключа: {key}")
        return True
    except Exception as e:
        session.rollback()
        logger.error(f"Ошибка при обновлении текста для ключа '{key}': {e}")
        return False