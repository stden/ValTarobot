"""
Обработчики команд Telegram бота с использованием aiogram и DynamoDB.
Переписано с python-telegram-bot на aiogram.
"""

import logging
import random
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple, Any, Union, Callable

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest

from services.storage_service import get_text


# Helper function for button texts (uses get_text from PostgreSQL)
def get_button_text(button_id: str, check_visibility: bool = True) -> str:
    """Get button text from PostgreSQL database."""
    return get_text(button_id)


from dynamo_tarot_data import get_daily_card, get_random_card, get_user_reading_history

# Используем сервисы вместо прямых вызовов к базе данных
from services.storage_service import (
    register_user as register_user_storage,
    get_user,
    save_user_message as save_user_msg,
    save_bot_message as save_bot_msg,
)
from services.reading_service import create_reading
from services.card_service import get_card_by_id


# Обёртки для сохранения сообщений с правильными параметрами
def save_user_message(telegram_id: int, chat_id: int, message_text: str, message_type: str = "text"):
    """Save user message with message_id from chat_id and timestamp"""
    import time

    message_id = f"user_{telegram_id}_{chat_id}_{int(time.time()*1000)}"
    return save_user_msg(
        telegram_id=telegram_id,
        message_id=message_id,
        message_text=message_text,
        message_type=message_type,
        command=message_text if message_type == "command" else None,
    )


def save_bot_message(telegram_id: int, chat_id: int, message_text: str, message_type: str = "text"):
    """Save bot message with message_id from chat_id and timestamp"""
    import time

    message_id = f"bot_{telegram_id}_{chat_id}_{int(time.time()*1000)}"
    return save_bot_msg(
        telegram_id=telegram_id, message_id=message_id, message_text=message_text, message_type=message_type
    )


# Заглушки для функций, которые пока не реализованы
def update_user(*args, **kwargs):
    """Временная заглушка для обновления пользователя"""
    return True


def complete_onboarding(telegram_id: int, display_name: str, gender: str) -> bool:
    """
    Complete user onboarding - save display name, gender and mark onboarding as done.

    Args:
        telegram_id: User's Telegram ID
        display_name: User's chosen display name
        gender: User's gender ('male' or 'female')

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        from db_postgresql import db_manager
        from models.postgresql_models import User
        from datetime import datetime

        with db_manager.get_session() as session:
            user = session.query(User).filter_by(telegram_id=telegram_id).first()

            if user:
                user.display_name = display_name
                user.gender = gender
                user.onboarding_completed = True
                user.updated_at = datetime.utcnow()
                logger.info(f"Onboarding completed for user {telegram_id}")
                return True
            else:
                logger.error(f"User {telegram_id} not found for onboarding")
                return False
    except Exception as e:
        logger.error(f"Error completing onboarding for user {telegram_id}: {e}")
        return False


# Настройка логирования
logger = logging.getLogger(__name__)


# Определение состояний FSM для разговора
class ConversationStates(StatesGroup):
    choosing_layout = State()
    asking_name = State()
    asking_gender = State()


# Создаем роутер для обработчиков
router = Router()


async def safe_edit_message_text(query: CallbackQuery, text: str, parse_mode=None, reply_markup=None, **kwargs):
    """
    Безопасно обновляет текст сообщения, обрабатывая ошибку "Message is not modified".

    Args:
        query: Объект callback_query
        text: Новый текст сообщения
        parse_mode: Режим форматирования (Markdown, HTML, и т.д.)
        reply_markup: Клавиатура для сообщения
        **kwargs: Дополнительные аргументы для edit_message_text

    Returns:
        bool: True, если сообщение обновлено, False в противном случае
    """
    # Если текст не изменился, не обновляем сообщение
    if hasattr(query, "message") and hasattr(query.message, "text") and query.message.text == text:
        logger.debug("Текст сообщения не изменился, пропускаем обновление")
        return False

    try:
        await query.message.edit_text(text=text, parse_mode=parse_mode, reply_markup=reply_markup, **kwargs)
        return True
    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            logger.debug("Сообщение не изменилось: %s", str(e))
            return False
        else:
            # Пробрасываем другие ошибки BadRequest
            logger.error("Ошибка при редактировании сообщения: %s", str(e))
            raise
    except Exception as e:
        logger.error("Неожиданная ошибка при редактировании сообщения: %s", str(e))
        raise


@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    """Обработка команды /start."""
    import time

    start_time = time.time()
    logger.info(f"[TIMING] /start начало обработки для пользователя {message.from_user.id}")

    user = message.from_user

    # Регистрируем пользователя в базе данных
    t1 = time.time()
    success = register_user_storage(
        telegram_id=user.id, username=user.username, first_name=user.first_name, last_name=user.last_name
    )
    logger.info(f"[TIMING] register_user_storage: {(time.time() - t1)*1000:.2f}ms")

    if not success:
        logger.error(f"Ошибка при регистрации пользователя {user.id}")

    # Сохраняем сообщение пользователя в БД
    t2 = time.time()
    try:
        save_user_message(
            telegram_id=user.id, chat_id=message.chat.id, message_text=message.text, message_type="command"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении сообщения пользователя: {e}")
    logger.info(f"[TIMING] save_user_message: {(time.time() - t2)*1000:.2f}ms")

    # Проверяем, завершил ли пользователь онбординг
    t3 = time.time()
    try:
        user_data = get_user(user.id)
        logger.info(f"[TIMING] get_user (онбординг): {(time.time() - t3)*1000:.2f}ms")
        if user_data and not user_data.get("onboarding_completed"):
            # Если онбординг не завершен, начинаем процесс онбординга
            await message.reply(
                "Привет! Я Валерия, твой персональный таролог. Прежде чем мы начнем, "
                "я хотела бы узнать тебя получше. Как тебя зовут?"
            )
            await state.set_state(ConversationStates.asking_name)
            logger.info(f"[TIMING] /start полное время: {(time.time() - start_time)*1000:.2f}ms")
            return
    except Exception as e:
        logger.error(f"Ошибка при проверке статуса онбординга: {e}")
        logger.info(f"[TIMING] get_user (онбординг) с ошибкой: {(time.time() - t3)*1000:.2f}ms")

    # Создаем клавиатуру
    t4 = time.time()
    keyboard = []

    # Добавляем кнопку карты дня, если она видима
    daily_button_text = get_button_text("daily_button")
    if daily_button_text:
        keyboard.append([InlineKeyboardButton(text=daily_button_text, callback_data="daily")])

    # Добавляем кнопку индивидуального расклада
    custom_button_text = get_button_text("custom_button")
    if custom_button_text:
        keyboard.append([InlineKeyboardButton(text=custom_button_text, callback_data="custom")])

    # Добавляем кнопку для открытия mini-app
    import os
    mini_app_url = os.environ.get("MINI_APP_URL", "https://your-domain.com/mini-app")
    keyboard.append([InlineKeyboardButton(text="🔮 Открыть приложение", web_app=WebAppInfo(url=mini_app_url))])

    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
    logger.info(f"[TIMING] создание клавиатуры: {(time.time() - t4)*1000:.2f}ms")

    # Получаем приветственный текст
    t5 = time.time()
    display_name = user.first_name
    try:
        user_data = get_user(user.id)
        if user_data and user_data.get("display_name"):
            display_name = user_data["display_name"]
    except Exception as e:
        logger.error(f"Ошибка при получении display_name: {e}")
    logger.info(f"[TIMING] get_user (display_name): {(time.time() - t5)*1000:.2f}ms")

    t6 = time.time()
    greeting_text = get_text("start_greeting", user_first_name=display_name)
    choose_option = get_text("choose_option")
    logger.info(f"[TIMING] get_text (2 вызова): {(time.time() - t6)*1000:.2f}ms")

    t7 = time.time()
    bot_response_text = f"{greeting_text}\n\n{choose_option}"
    sent_message = await message.reply(bot_response_text, reply_markup=reply_markup)
    logger.info(f"[TIMING] message.reply: {(time.time() - t7)*1000:.2f}ms")

    # Сохраняем ответ бота в БД
    t8 = time.time()
    try:
        save_bot_message(
            telegram_id=user.id, chat_id=message.chat.id, message_text=bot_response_text, message_type="reply"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении ответа бота: {e}")
    logger.info(f"[TIMING] save_bot_message: {(time.time() - t8)*1000:.2f}ms")

    await state.set_state(ConversationStates.choosing_layout)
    logger.info(f"[TIMING] /start полное время: {(time.time() - start_time)*1000:.2f}ms")


@router.message(Command("help"))
async def help_command(message: Message):
    """Обработка команды /help."""
    help_text = get_text("help_text")

    # Сохраняем сообщение пользователя в БД
    try:
        save_user_message(
            telegram_id=message.from_user.id, chat_id=message.chat.id, message_text=message.text, message_type="command"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении сообщения пользователя: {e}")

    # Используем HTML для форматирования
    await message.reply(help_text, parse_mode="HTML")  # Используем HTML, так как он более предсказуемый


@router.message(Command("daily"))
async def daily_command(message: Message):
    """Обработка команды /daily с использованием OpenAI для интерпретации."""
    user = message.from_user

    # Используем сервис сообщений для сохранения сообщения пользователя
    from services.message_service import save_user_message

    save_user_message(telegram_id=user.id, chat_id=message.chat.id, message_text=message.text, message_type="command")

    # Используем сервис карт для получения ежедневной карты
    from services.card_service import get_daily_card, check_daily_card_availability

    # Проверяем доступность карты дня
    can_get_card, time_until = check_daily_card_availability(user.id)

    if not can_get_card:
        # Если карта недоступна, показываем сколько осталось до следующей карты
        from services.storage_service import get_text

        await message.reply(
            get_text("daily_unavailable", time_until=time_until),
            parse_mode="HTML",  # Используем HTML вместо Markdown для более предсказуемого форматирования
        )
        return

    # Получаем ежедневную карту для пользователя
    daily_result = get_daily_card(user.id)

    # Если даже после всех попыток у нас нет карты дня, сообщаем об ошибке и выходим
    if not daily_result:
        from services.storage_service import get_text

        await message.reply(
            get_text("daily_unavailable_unknown"),
            parse_mode="HTML",  # Используем HTML вместо Markdown для более предсказуемого форматирования
        )
        return

    # Сообщение о том, что бот думает
    from services.storage_service import get_text

    thinking_msg = await message.reply(get_text("openai_thinking"))

    # Получаем информацию о карте
    card = daily_result["card"]
    is_reversed = daily_result["is_reversed"]

    try:
        # Используем сервис OpenAI для улучшения значения карты
        from services.openai_service import enhance_card_meaning

        # Получаем базовое значение карты
        basic_meaning = card["reversed_meaning"] if is_reversed else card["upright_meaning"]

        # Получаем расширенное значение от OpenAI
        enhanced_meaning = enhance_card_meaning(card["name"], is_reversed, basic_meaning)

        # Формируем сообщение
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        header = get_text("openai_daily_enhanced")

        # Используем HTML-форматирование вместо Markdown
        message_text = f"{header}<b>{card['name']}</b> ({orientation})\n\n{card['description']}\n\n{enhanced_meaning}"

        # Удаляем сообщение о том, что бот думает
        await thinking_msg.delete()

        # Отправляем результат
        await message.reply(
            message_text, parse_mode="HTML"  # Используем HTML вместо Markdown для более предсказуемого форматирования
        )

    except Exception as e:
        logger.error(f"Ошибка при использовании OpenAI для daily: {str(e)}")

        # В случае ошибки с OpenAI, отправляем обычное сообщение
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        meaning = card["reversed_meaning"] if is_reversed else card["upright_meaning"]

        # Получаем текст из шаблона, но будем использовать HTML-форматирование
        message_text = get_text(
            "card_full_format",
            name=card["name"],
            orientation=orientation,
            description=card["description"],
            meaning=meaning,
        )

        # Заменяем Markdown-форматирование на HTML-форматирование, если оно есть
        message_text = message_text.replace("*", "<b>").replace("*", "</b>")

        header = get_text("daily_card_header")
        message_text = f"{header}{message_text}"

        # Удаляем сообщение о том, что бот думает
        await thinking_msg.delete()

        await message.reply(
            message_text, parse_mode="HTML"  # Используем HTML вместо Markdown для более предсказуемого форматирования
        )


@router.callback_query(F.data == "daily")
async def daily_button_handler(query: CallbackQuery):
    """Обработка нажатия на кнопку 'Карта дня'."""
    await query.answer()

    # Сохраняем сообщение пользователя (нажатие кнопки) в БД
    try:
        save_user_message(
            telegram_id=query.from_user.id,
            chat_id=query.message.chat.id,
            message_text=query.data,
            message_type="callback",
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении callback пользователя: {e}")

    try:
        # Имитируем команду /daily
        new_text = get_text("getting_daily")

        # Используем безопасную функцию для обновления сообщения
        if not await safe_edit_message_text(query, new_text):
            # Если сообщение не было обновлено (например, текст не изменился),
            # отправляем новое сообщение
            await query.message.reply(new_text)
    except Exception as e:
        logger.error(f"Ошибка при изменении сообщения: {e}")
        # Отправляем новое сообщение вместо редактирования
        await query.message.reply(get_text("getting_daily"))

    # Обрабатываем логику daily_command здесь
    user = query.from_user

    # Получаем ежедневную карту для пользователя
    daily_result = get_daily_card(user.id)

    if not daily_result:
        # Пользователь уже получал карту сегодня
        try:
            user_data = get_user(user.id)
            if not user_data:
                logger.error(f"Пользователь {user.id} не найден")
                return

            last_reading_date = user_data["last_reading_date"]

            # Используем timezone для корректной работы с датами
            from datetime import timezone

            # Вычисляем время до следующего гадания, приводя обе даты к UTC
            now = datetime.now(timezone.utc)
            if last_reading_date.tzinfo is None:
                # Если у последней даты чтения нет информации о часовом поясе,
                # предполагаем что она в UTC и добавляем эту информацию
                last_reading_date = last_reading_date.replace(tzinfo=timezone.utc)

            next_available = last_reading_date + timedelta(days=1)
            time_remaining = next_available - now

            # Если время просрочено, генерируем новую карту
            if time_remaining.total_seconds() <= 0:
                logger.info(f"Время для новой карты дня для пользователя {user.id} наступило, генерируем новую карту")
                # Получаем или генерируем случайную карту
                card_data, is_reversed = get_random_card()

                # Устанавливаем её как карту дня
                daily_result = {"card": card_data, "is_reversed": is_reversed}

                # Обновляем последнюю дату чтения у пользователя
                update_user(user.id, last_reading_date=now)
            else:
                # Иначе показываем сколько осталось до следующей карты
                hours, remainder = divmod(time_remaining.total_seconds(), 3600)
                minutes, seconds = divmod(remainder, 60)

                time_until = f"{int(hours)}h {int(minutes)}m"

                await safe_edit_message_text(
                    query, get_text("daily_unavailable", time_until=time_until), parse_mode="Markdown"
                )
                return

        except Exception as e:
            logger.error(f"Ошибка при получении информации о пользователе: {e}")
            # В случае ошибки, все равно даем пользователю карту
            logger.info(f"Из-за ошибки, выдаем новую карту дня для пользователя {user.id}")
            # Получаем или генерируем случайную карту
            card_data, is_reversed = get_random_card()

            # Устанавливаем её как карту дня
            daily_result = {"card": card_data, "is_reversed": is_reversed}

        # Если даже после всех попыток у нас нет карты дня, сообщаем об ошибке и выходим
        if not daily_result:
            await safe_edit_message_text(query, get_text("daily_unavailable_unknown"), parse_mode="Markdown")
            return

    # Получаем информацию о карте
    card = daily_result["card"]
    is_reversed = daily_result["is_reversed"]

    try:
        # Импортируем здесь, чтобы избежать циклических импортов
        from scripts.gpt_handler import enhance_card_meaning

        # Получаем базовое значение карты
        basic_meaning = card["reversed_meaning"] if is_reversed else card["upright_meaning"]

        # Получаем расширенное значение от OpenAI
        enhanced_meaning = enhance_card_meaning(card["name"], is_reversed, basic_meaning)

        # Формируем сообщение
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        header = get_text("openai_daily_enhanced")

        message_text = f"{header}*{card['name']}* ({orientation})\n\n{card['description']}\n\n{enhanced_meaning}"

        # Отправляем результат
        await safe_edit_message_text(query, message_text, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Ошибка при использовании OpenAI для daily: {str(e)}")

        # В случае ошибки с OpenAI, отправляем обычное сообщение
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        meaning = card["reversed_meaning"] if is_reversed else card["upright_meaning"]

        message_text = get_text(
            "card_full_format",
            name=card["name"],
            orientation=orientation,
            description=card["description"],
            meaning=meaning,
        )

        header = get_text("daily_card_header")
        message_text = f"{header}{message_text}"

        await safe_edit_message_text(query, message_text, parse_mode="Markdown")


@router.callback_query(F.data == "custom")
async def custom_button_handler(query: CallbackQuery, state: FSMContext):
    """Обработка нажатия на кнопку 'Индивидуальный расклад'."""
    await query.answer()

    # Сохраняем сообщение пользователя (нажатие кнопки) в БД
    try:
        save_user_message(
            telegram_id=query.from_user.id,
            chat_id=query.message.chat.id,
            message_text=query.data,
            message_type="callback",
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении callback пользователя: {e}")

    keyboard = []

    # Добавляем кнопки типов раскладов, только если они видимы
    one_card_text = get_button_text("one_card_button")
    if one_card_text:
        keyboard.append([InlineKeyboardButton(text=one_card_text, callback_data="layout_single")])

    three_cards_text = get_button_text("three_cards_button")
    if three_cards_text:
        keyboard.append([InlineKeyboardButton(text=three_cards_text, callback_data="layout_three")])

    celtic_cross_text = get_button_text("celtic_cross_button")
    if celtic_cross_text:
        keyboard.append([InlineKeyboardButton(text=celtic_cross_text, callback_data="layout_celtic")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

    await safe_edit_message_text(query, get_text("custom_spread_prompt"), reply_markup=reply_markup)

    await state.set_state(ConversationStates.choosing_layout)


def _create_single_card_reading(user_id: int) -> tuple[str, bool]:
    """Create single card reading and return message text and success status."""
    card_data, is_reversed = get_random_card()

    if not card_data:
        return get_text("error_card_selection"), False

    # Create cards data
    cards_data = [
        {"card_id": card_data["id"], "name": card_data["name"], "position": "present", "is_reversed": is_reversed}
    ]

    # Create reading
    create_reading(telegram_id=user_id, layout_type="single", cards=cards_data)

    # Format message
    orientation = get_text("reversed") if is_reversed else get_text("upright")
    meaning = card_data["reversed_meaning"] if is_reversed else card_data["upright_meaning"]

    card_text = get_text(
        "card_full_format",
        name=card_data["name"],
        orientation=orientation,
        description=card_data["description"],
        meaning=meaning,
    )

    header = get_text("single_card_header")
    return f"{header}{card_text}", True


def _create_three_card_reading(user_id: int) -> tuple[str, bool]:
    """Create three card reading and return message text and success status."""
    positions = ["past", "present", "future"]
    cards_data = []

    # Get three random cards
    for i in range(3):
        card_data, is_reversed = get_random_card()
        if not card_data:
            continue

        cards_data.append(
            {
                "card_id": card_data["id"],
                "name": card_data["name"],
                "position": positions[i],
                "is_reversed": is_reversed,
            }
        )

    if len(cards_data) < 3:
        return get_text("error_card_selection"), False

    # Create reading
    create_reading(telegram_id=user_id, layout_type="three", cards=cards_data)

    # Format message
    message_text = get_text("three_card_header")

    for card_info in cards_data:
        card_data = get_card_by_id(card_info["card_id"])
        if not card_data:
            continue

        position = card_info["position"].capitalize()
        is_reversed = card_info["is_reversed"]
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        meaning = card_data["reversed_meaning"] if is_reversed else card_data["upright_meaning"]

        position_text = get_text(
            "card_position_format", position=position, name=card_data["name"], orientation=orientation
        )
        meaning_text = get_text("card_meaning_format", meaning=meaning)
        message_text += f"{position_text}{meaning_text}"

    return message_text, True


def _create_celtic_reading(user_id: int) -> tuple[str, bool]:
    """Create celtic cross reading and return message text and success status."""
    positions = [
        "present",
        "challenge",
        "foundation",
        "past",
        "crown",
        "future",
        "self",
        "environment",
        "hopes",
        "outcome",
    ]
    cards_data = []

    # Get ten random cards
    for i in range(10):
        card_data, is_reversed = get_random_card()
        if not card_data:
            continue

        cards_data.append(
            {
                "card_id": card_data["id"],
                "name": card_data["name"],
                "position": positions[i] if i < len(positions) else f"position_{i}",
                "is_reversed": is_reversed,
            }
        )

    if len(cards_data) < 10:
        return get_text("error_card_selection"), False

    # Create reading
    create_reading(telegram_id=user_id, layout_type="celtic", cards=cards_data)

    # Format message
    header = get_text("celtic_cross_header")
    note = get_text("celtic_cross_note")
    message_text = f"{header}{note}"

    for card_info in cards_data:
        position = card_info["position"].capitalize()
        card_data = get_card_by_id(card_info["card_id"])
        if not card_data:
            continue

        is_reversed = card_info["is_reversed"]
        orientation = get_text("reversed") if is_reversed else get_text("upright")

        position_text = get_text(
            "card_position_format", position=position, name=card_data["name"], orientation=orientation
        )
        message_text += position_text

    footer = get_text("celtic_cross_footer")
    message_text += footer

    return message_text, True


@router.callback_query(F.data.startswith("layout_"))
async def layout_button_handler(query: CallbackQuery, state: FSMContext):
    """Обработка нажатия на кнопки выбора расклада."""
    await query.answer()

    # Save user callback
    try:
        save_user_message(
            telegram_id=query.from_user.id,
            chat_id=query.message.chat.id,
            message_text=query.data,
            message_type="callback",
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении callback: {e}")

    layout_type = query.data.replace("layout_", "")
    layout_name = get_text(f"layout_{layout_type}")

    await safe_edit_message_text(query, get_text("preparing_reading", layout_name=layout_name))

    # Create reading using helper functions
    reading_functions = {
        "single": _create_single_card_reading,
        "three": _create_three_card_reading,
        "celtic": _create_celtic_reading,
    }

    reading_func = reading_functions.get(layout_type)
    if reading_func:
        message_text, success = reading_func(query.from_user.id)
        if not success:
            await safe_edit_message_text(query, message_text, parse_mode="Markdown")
            await state.clear()
            return
    else:
        message_text = get_text("error_invalid_layout")

    # Send message
    await query.message.edit_text(message_text, parse_mode="Markdown")
    await state.clear()


@router.message(Command("history"))
async def history_command(message: Message):
    """Обработка команды /history."""
    user = message.from_user

    # Получаем историю чтений пользователя
    readings = get_user_reading_history(user.id)

    if not readings:
        await message.reply(get_text("history_empty"))
        return

    message_text = get_text("history_header")

    for i, reading in enumerate(readings, 1):
        # Получаем название расклада
        layout_key = f"layout_{reading['layout_type']}"
        layout_name = get_text(layout_key)

        # Форматируем дату в читаемый формат
        date_str = reading["timestamp"].strftime("%Y-%m-%d %H:%M")

        entry_text = get_text("history_entry_format", num=i, layout=layout_name, date=date_str)
        message_text += entry_text

        if i >= 10:  # Limit to 10 readings
            break

    await message.reply(message_text, parse_mode="Markdown")


@router.message(ConversationStates.asking_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка ввода имени пользователя."""
    user = message.from_user
    name = message.text.strip()

    # Проверяем, что это не команда
    if name.startswith('/'):
        await message.reply(
            "Пожалуйста, введи своё имя (не команду). Как тебя зовут?"
        )
        return

    # Проверяем минимальную длину имени
    if len(name) < 2:
        await message.reply(
            "Имя слишком короткое. Пожалуйста, введи своё настоящее имя."
        )
        return

    # Сохраняем имя в состоянии для последующего использования
    await state.update_data(display_name=name)

    # Создаем клавиатуру для выбора пола
    keyboard = [
        [InlineKeyboardButton(text="Мужчина", callback_data="gender_male")],
        [InlineKeyboardButton(text="Женщина", callback_data="gender_female")],
    ]
    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

    await message.reply(
        f"Приятно познакомиться, {name}! Теперь, пожалуйста, выбери свой пол:", reply_markup=reply_markup
    )

    await state.set_state(ConversationStates.asking_gender)


@router.callback_query(F.data.startswith("gender_"))
async def process_gender(query: CallbackQuery, state: FSMContext):
    """Обработка выбора пола пользователя."""
    await query.answer()

    user = query.from_user
    gender = "male" if query.data == "gender_male" else "female"

    # Получаем имя из состояния
    state_data = await state.get_data()
    display_name = state_data.get("display_name", user.first_name)

    # Сохраняем информацию в базе данных через сервис
    try:
        success = complete_onboarding(user.id, display_name, gender)
        if success:
            logger.info(f"Онбординг завершен для пользователя {user.id}: имя={display_name}, пол={gender}")
        else:
            logger.warning(f"Не удалось завершить онбординг для пользователя {user.id}")
    except Exception as e:
        logger.error(f"Ошибка при сохранении данных онбординга: {e}")

    # Создаем клавиатуру для основного меню
    keyboard = []

    # Добавляем кнопку карты дня, если она видима
    daily_button_text = get_button_text("daily_button")
    if daily_button_text:
        keyboard.append([InlineKeyboardButton(text=daily_button_text, callback_data="daily")])

    # Добавляем кнопку индивидуального расклада
    custom_button_text = get_button_text("custom_button")
    if custom_button_text:
        keyboard.append([InlineKeyboardButton(text=custom_button_text, callback_data="custom")])

    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)

    # Формируем приветственное сообщение
    greeting_text = get_text("start_greeting", user_first_name=display_name)
    choose_option = get_text("choose_option")

    # Обновляем сообщение с выбором пола на приветственное сообщение
    await query.message.edit_text(
        f"Спасибо! Данные сохранены.\n\n{greeting_text}\n\n{choose_option}", reply_markup=reply_markup
    )

    await state.set_state(ConversationStates.choosing_layout)


# Функция для регистрации всех обработчиков
def register_handlers(dp: Dispatcher):
    """Регистрирует все обработчики команд и сообщений."""
    # Регистрируем роутер с обработчиками
    dp.include_router(router)

    # Импортируем обработчики раскладов
    try:
        from scripts.complex_reading_handler import complex_reading_router

        dp.include_router(complex_reading_router)
        logger.info("Зарегистрирован обработчик комплексного расклада")
    except Exception as e:
        logger.error(f"Ошибка при регистрации обработчика комплексного расклада: {e}")

    try:
        from scripts.advanced_layouts import advanced_layout_router

        dp.include_router(advanced_layout_router)
        logger.info("Зарегистрирован обработчик продвинутых раскладов")
    except Exception as e:
        logger.error(f"Ошибка при регистрации обработчика продвинутых раскладов: {e}")

    logger.info("Все обработчики зарегистрированы")

    # Регистрируем обработчик голосовых сообщений
    try:
        from voice_router import voice_router
        dp.include_router(voice_router)
        logger.info("Зарегистрирован обработчик голосовых сообщений (Whisper)")
    except Exception as e:
        logger.warning(f"Voice handler not available: {e}")
