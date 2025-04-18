"""
Обработчики команд Telegram бота с использованием DynamoDB.
"""
import logging
import random
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple, Any, Union, Callable

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Message
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, ConversationHandler, MessageHandler, filters
from telegram.error import BadRequest

from dynamo_bot_texts import get_text
from dynamo_buttons import get_button_text
from dynamo_tarot_data import (
    get_daily_card,
    get_random_card,
    get_user_reading_history,
    register_user
)
from dynamo_models import (
    UserModel, ReadingModel, CardModel, CardMap, UserMessageModel,
    init_dynamodb
)

# Настройка логирования
logger = logging.getLogger(__name__)

# Состояния разговора
CHOOSING_LAYOUT = 0
ASKING_NAME = 1
ASKING_GENDER = 2

def safe_edit_message_text(query, context, text, parse_mode=None, reply_markup=None, **kwargs):
    """
    Безопасно обновляет текст сообщения, обрабатывая ошибку "Message is not modified".

    Args:
        query: Объект callback_query
        context: Контекст телеграм бота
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
        context.bot.edit_message_text(
            text=text,
            chat_id=query.message.chat_id,
            message_id=query.message.message_id,
            parse_mode=parse_mode,
            reply_markup=reply_markup,
            **kwargs
        )
        return True
    except BadRequest as e:
        if "Message is not modified" in str(e):
            logger.debug("Сообщение не изменилось: %s", str(e))
            return False
        else:
            # Пробрасываем другие ошибки BadRequest
            logger.error("Ошибка при редактировании сообщения: %s", str(e))
            raise
    except Exception as e:
        logger.error("Неожиданная ошибка при редактировании сообщения: %s", str(e))
        raise

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /start."""
    logger.debug(f"Получена команда /start от пользователя {update.effective_user.id}")
    user = update.effective_user

    # Регистрируем пользователя в базе данных
    success = register_user(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )

    if not success:
        logger.error(f"Ошибка при регистрации пользователя {user.id}")

    # Сохраняем сообщение пользователя в БД
    try:
        UserMessageModel.save_user_message(
            telegram_id=user.id,
            chat_id=update.effective_chat.id,
            message_text=update.message.text,
            message_type="command"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении сообщения пользователя: {e}")

    # Проверяем, завершил ли пользователь онбординг
    try:
        user_model = UserModel.get(user.id)
        if not user_model.onboarding_completed:
            # Если онбординг не завершен, начинаем процесс онбординга
            await update.message.reply_text(
                "Привет! Я Валерия, твой персональный таролог. Прежде чем мы начнем, "
                "я хотела бы узнать тебя получше. Как тебя зовут?"
            )
            return ASKING_NAME
    except Exception as e:
        logger.error(f"Ошибка при проверке статуса онбординга: {e}")
        # В случае ошибки продолжаем обычный процесс

    # Создаем клавиатуру
    keyboard = []

    # Добавляем кнопку карты дня, если она видима
    daily_button_text = get_button_text("daily_button")
    if daily_button_text:
        keyboard.append([InlineKeyboardButton(daily_button_text, callback_data="daily")])

    # Добавляем кнопку индивидуального расклада
    custom_button_text = get_button_text("custom_button")
    if custom_button_text:
        keyboard.append([InlineKeyboardButton(custom_button_text, callback_data="custom")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    # Получаем приветственный текст
    # Используем display_name, если он есть, иначе используем first_name
    display_name = user.first_name
    try:
        user_model = UserModel.get(user.id)
        if user_model.display_name:
            display_name = user_model.display_name
    except Exception as e:
        logger.error(f"Ошибка при получении display_name: {e}")

    greeting_text = get_text("start_greeting", user_first_name=display_name)
    choose_option = get_text("choose_option")

    logger.debug("Отправка приветственного сообщения с клавиатурой")
    await update.message.reply_text(
        f"{greeting_text}\n\n{choose_option}",
        reply_markup=reply_markup
    )

    return CHOOSING_LAYOUT

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /help."""
    help_text = get_text("help_text")

    # Сохраняем сообщение пользователя в БД
    try:
        UserMessageModel.save_user_message(
            telegram_id=update.effective_user.id,
            chat_id=update.effective_chat.id,
            message_text=update.message.text,
            message_type="command"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении сообщения пользователя: {e}")

    # Используем MarkdownV2 вместо Markdown для лучшей совместимости
    await update.message.reply_text(
        help_text,
        parse_mode="HTML"  # Изменяем на HTML, так как он более предсказуемый
    )

async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /daily с использованием OpenAI для интерпретации."""
    user = update.effective_user

    # Сохраняем сообщение пользователя в БД
    try:
        UserMessageModel.save_user_message(
            telegram_id=user.id,
            chat_id=update.effective_chat.id,
            message_text=update.message.text,
            message_type="command"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении сообщения пользователя: {e}")

    # Получаем ежедневную карту для пользователя
    daily_result = get_daily_card(user.id)

    if not daily_result:
        # Пользователь уже получал карту сегодня
        # Попробуем получить пользователя, чтобы узнать время до следующего гадания
        try:
            user_model = UserModel.get(user.id)
            last_reading_date = user_model.last_reading_date

            # Используем timezone для корректной работы с датами
            from datetime import timezone

            # Вычисляем время до следующего гадания, приводя обе даты к UTC
            now = datetime.now(timezone.utc)
            if last_reading_date.tzinfo is None:
                # Если у последней даты чтения нет информации о часовом поясе,
                # предполагаем что она в UTC и добавляем эту информацию
                last_reading_date = last_reading_date.replace(tzinfo=timezone.utc)

            next_available = (last_reading_date + timedelta(days=1))
            time_remaining = next_available - now

            # Если время просрочено, генерируем новую карту
            if time_remaining.total_seconds() <= 0:
                logger.info(f"Время для новой карты дня для пользователя {user.id} наступило, генерируем новую карту")
                # Получаем или генерируем случайную карту
                card_data, is_reversed = get_random_card()

                # Устанавливаем её как карту дня
                daily_result = {
                    'card': card_data,
                    'is_reversed': is_reversed
                }

                # Обновляем последнюю дату чтения у пользователя
                user_model.last_reading_date = now
                user_model.save()
            else:
                # Иначе показываем сколько осталось до следующей карты
                hours, remainder = divmod(time_remaining.total_seconds(), 3600)
                minutes, seconds = divmod(remainder, 60)

                time_until = f"{int(hours)}h {int(minutes)}m"

                await update.message.reply_text(
                    get_text("daily_unavailable", time_until=time_until),
                    parse_mode="Markdown"
                )
                return

        except Exception as e:
            logger.error(f"Ошибка при получении информации о пользователе: {e}")
            # В случае ошибки, все равно даем пользователю карту
            logger.info(f"Из-за ошибки, выдаем новую карту дня для пользователя {user.id}")
            # Получаем или генерируем случайную карту
            card_data, is_reversed = get_random_card()

            # Устанавливаем её как карту дня
            daily_result = {
                'card': card_data,
                'is_reversed': is_reversed
            }

        # Если даже после всех попыток у нас нет карты дня, сообщаем об ошибке и выходим
        if not daily_result:
            await update.message.reply_text(
                get_text("daily_unavailable_unknown"),
                parse_mode="Markdown"
            )
            return

    # Сообщение о том, что бот думает
    thinking_msg = await update.message.reply_text(
        get_text("openai_thinking")
    )

    # Получаем информацию о карте
    card = daily_result['card']
    is_reversed = daily_result['is_reversed']

    try:
        # Импортируем здесь, чтобы избежать циклических импортов
        from gpt_handler import enhance_card_meaning

        # Получаем базовое значение карты
        basic_meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']

        # Получаем расширенное значение от OpenAI
        enhanced_meaning = enhance_card_meaning(card['name'], is_reversed, basic_meaning)

        # Формируем сообщение
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        header = get_text("openai_daily_enhanced")

        message = f"{header}*{card['name']}* ({orientation})\n\n{card['description']}\n\n{enhanced_meaning}"

        # Удаляем сообщение о том, что бот думает
        await thinking_msg.delete()

        # Отправляем результат
        await update.message.reply_text(
            message,
            parse_mode="Markdown"
        )

    except Exception as e:
        logger.error(f"Ошибка при использовании OpenAI для daily: {str(e)}")

        # В случае ошибки с OpenAI, отправляем обычное сообщение
        orientation = get_text("reversed") if is_reversed else get_text("upright")
        meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']

        message = get_text("card_full_format", 
                          name=card['name'], 
                          orientation=orientation,
                          description=card['description'],
                          meaning=meaning)

        header = get_text("daily_card_header")
        message = f"{header}{message}"

        # Удаляем сообщение о том, что бот думает
        await thinking_msg.delete()

        await update.message.reply_text(
            message,
            parse_mode="Markdown"
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий на кнопки."""
    query = update.callback_query
    await query.answer()

    # Сохраняем сообщение пользователя (нажатие кнопки) в БД
    try:
        UserMessageModel.save_user_message(
            telegram_id=update.effective_user.id,
            chat_id=update.effective_chat.id,
            message_text=query.data,
            message_type="callback"
        )
    except Exception as e:
        logger.error(f"Ошибка при сохранении callback пользователя: {e}")

    message = ""

    if query.data == "daily":
        try:
            # Имитируем команду /daily
            current_text = query.message.text
            new_text = get_text("getting_daily")

            # Используем безопасную функцию для обновления сообщения
            if not safe_edit_message_text(query, context, new_text):
                # Если сообщение не было обновлено (например, текст не изменился),
                # отправляем новое сообщение
                await query.message.reply_text(new_text)
        except Exception as e:
            logger.error(f"Ошибка при изменении сообщения: {e}")
            # Отправляем новое сообщение вместо редактирования
            await query.message.reply_text(get_text("getting_daily"))

        # Обрабатываем логику daily_command здесь
        user = update.effective_user

        # Получаем ежедневную карту для пользователя
        daily_result = get_daily_card(user.id)

        if not daily_result:
            # Пользователь уже получал карту сегодня
            try:
                user_model = UserModel.get(user.id)
                last_reading_date = user_model.last_reading_date

                # Используем timezone для корректной работы с датами
                from datetime import timezone

                # Вычисляем время до следующего гадания, приводя обе даты к UTC
                now = datetime.now(timezone.utc)
                if last_reading_date.tzinfo is None:
                    # Если у последней даты чтения нет информации о часовом поясе,
                    # предполагаем что она в UTC и добавляем эту информацию
                    last_reading_date = last_reading_date.replace(tzinfo=timezone.utc)

                next_available = (last_reading_date + timedelta(days=1))
                time_remaining = next_available - now

                # Если время просрочено, генерируем новую карту
                if time_remaining.total_seconds() <= 0:
                    logger.info(f"Время для новой карты дня для пользователя {user.id} наступило, генерируем новую карту")
                    # Получаем или генерируем случайную карту
                    card_data, is_reversed = get_random_card()

                    # Устанавливаем её как карту дня
                    daily_result = {
                        'card': card_data,
                        'is_reversed': is_reversed
                    }

                    # Обновляем последнюю дату чтения у пользователя
                    user_model.last_reading_date = now
                    user_model.save()
                else:
                    # Иначе показываем сколько осталось до следующей карты
                    hours, remainder = divmod(time_remaining.total_seconds(), 3600)
                    minutes, seconds = divmod(remainder, 60)

                    time_until = f"{int(hours)}h {int(minutes)}m"

                    safe_edit_message_text(
                        query, 
                        context, 
                        get_text("daily_unavailable", time_until=time_until),
                        parse_mode="Markdown"
                    )
                    return

            except Exception as e:
                logger.error(f"Ошибка при получении информации о пользователе: {e}")
                # В случае ошибки, все равно даем пользователю карту
                logger.info(f"Из-за ошибки, выдаем новую карту дня для пользователя {user.id}")
                # Получаем или генерируем случайную карту
                card_data, is_reversed = get_random_card()

                # Устанавливаем её как карту дня
                daily_result = {
                    'card': card_data,
                    'is_reversed': is_reversed
                }

            # Если даже после всех попыток у нас нет карты дня, сообщаем об ошибке и выходим
            if not daily_result:
                safe_edit_message_text(
                    query, 
                    context, 
                    get_text("daily_unavailable_unknown"),
                    parse_mode="Markdown"
                )
                return

        # Получаем информацию о карте
        card = daily_result['card']
        is_reversed = daily_result['is_reversed']

        try:
            # Импортируем здесь, чтобы избежать циклических импортов
            from gpt_handler import enhance_card_meaning

            # Получаем базовое значение карты
            basic_meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']

            # Получаем расширенное значение от OpenAI
            enhanced_meaning = enhance_card_meaning(card['name'], is_reversed, basic_meaning)

            # Формируем сообщение
            orientation = get_text("reversed") if is_reversed else get_text("upright")
            header = get_text("openai_daily_enhanced")

            message = f"{header}*{card['name']}* ({orientation})\n\n{card['description']}\n\n{enhanced_meaning}"

            # Отправляем результат
            safe_edit_message_text(
                query, 
                context, 
                message,
                parse_mode="Markdown"
            )

        except Exception as e:
            logger.error(f"Ошибка при использовании OpenAI для daily: {str(e)}")

            # В случае ошибки с OpenAI, отправляем обычное сообщение
            orientation = get_text("reversed") if is_reversed else get_text("upright")
            meaning = card['reversed_meaning'] if is_reversed else card['upright_meaning']

            message = get_text("card_full_format", 
                              name=card['name'], 
                              orientation=orientation,
                              description=card['description'],
                              meaning=meaning)

            header = get_text("daily_card_header")
            message = f"{header}{message}"

            safe_edit_message_text(
                query, 
                context, 
                message,
                parse_mode="Markdown"
            )

        return

    elif query.data == "custom":
        keyboard = []

        # Добавляем кнопки типов раскладов, только если они видимы
        one_card_text = get_button_text("one_card_button")
        if one_card_text:
            keyboard.append([InlineKeyboardButton(one_card_text, callback_data="layout_single")])

        three_cards_text = get_button_text("three_cards_button")
        if three_cards_text:
            keyboard.append([InlineKeyboardButton(three_cards_text, callback_data="layout_three")])

        celtic_cross_text = get_button_text("celtic_cross_button")
        if celtic_cross_text:
            keyboard.append([InlineKeyboardButton(celtic_cross_text, callback_data="layout_celtic")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        safe_edit_message_text(
            query, 
            context, 
            get_text("custom_spread_prompt"),
            reply_markup=reply_markup
        )
        return CHOOSING_LAYOUT

    elif query.data.startswith("layout_"):
        layout_type = query.data.replace("layout_", "")
        layout_name = get_text(f"layout_{layout_type}")
        safe_edit_message_text(
            query, 
            context, 
            get_text("preparing_reading", layout_name=layout_name)
        )

        user = update.effective_user

        # Создаем чтение в зависимости от типа расклада
        if layout_type == "single":
            # Получаем случайную карту
            card_data, is_reversed = get_random_card()

            if not card_data:
                safe_edit_message_text(
                    query, 
                    context, 
                    get_text("error_card_selection"),
                    parse_mode="Markdown"
                )
                return ConversationHandler.END

            # Создаем данные о картах для чтения
            cards_data = [{
                'card_id': card_data['id'],
                'name': card_data['name'],
                'position': 'present',
                'is_reversed': is_reversed
            }]

            # Создаем чтение
            reading = ReadingModel.create_reading(
                telegram_id=user.id,
                layout_type='single',
                cards=cards_data
            )

            # Формируем сообщение
            orientation = get_text("reversed") if is_reversed else get_text("upright")
            meaning = card_data['reversed_meaning'] if is_reversed else card_data['upright_meaning']

            card_text = get_text("card_full_format", 
                                name=card_data['name'], 
                                orientation=orientation,
                                description=card_data['description'],
                                meaning=meaning)

            header = get_text("single_card_header")
            message = f"{header}{card_text}"

        elif layout_type == "three":
            # Позиции для трех карт
            positions = ["past", "present", "future"]
            cards_data = []

            # Получаем три случайные карты
            for i in range(3):
                card_data, is_reversed = get_random_card()
                if not card_data:
                    continue

                cards_data.append({
                    'card_id': card_data['id'],
                    'name': card_data['name'],
                    'position': positions[i],
                    'is_reversed': is_reversed
                })

            if len(cards_data) < 3:
                safe_edit_message_text(
                    query, 
                    context, 
                    get_text("error_card_selection"),
                    parse_mode="Markdown"
                )
                return ConversationHandler.END

            # Создаем чтение
            reading = ReadingModel.create_reading(
                telegram_id=user.id,
                layout_type='three',
                cards=cards_data
            )

            # Формируем сообщение
            message = get_text("three_card_header")

            for card_info in cards_data:
                # Получаем данные карты
                card_data = get_card_by_id(card_info['card_id'])
                if not card_data:
                    continue

                position = card_info['position'].capitalize()
                is_reversed = card_info['is_reversed']

                orientation = get_text("reversed") if is_reversed else get_text("upright")
                meaning = card_data['reversed_meaning'] if is_reversed else card_data['upright_meaning']

                position_text = get_text("card_position_format", 
                                        position=position, 
                                        name=card_data['name'], 
                                        orientation=orientation)
                meaning_text = get_text("card_meaning_format", meaning=meaning)

                message += f"{position_text}{meaning_text}"

        elif layout_type == "celtic":
            # Позиции для кельтского креста
            positions = [
                "present", "challenge", "foundation", "past", "crown", 
                "future", "self", "environment", "hopes", "outcome"
            ]
            cards_data = []

            # Получаем десять случайных карт
            for i in range(10):
                card_data, is_reversed = get_random_card()
                if not card_data:
                    continue

                cards_data.append({
                    'card_id': card_data['id'],
                    'name': card_data['name'],
                    'position': positions[i] if i < len(positions) else f"position_{i}",
                    'is_reversed': is_reversed
                })

            if len(cards_data) < 10:
                safe_edit_message_text(
                    query, 
                    context, 
                    get_text("error_card_selection"),
                    parse_mode="Markdown"
                )
                return ConversationHandler.END

            # Создаем чтение
            reading = ReadingModel.create_reading(
                telegram_id=user.id,
                layout_type='celtic',
                cards=cards_data
            )

            # Формируем сообщение
            header = get_text("celtic_cross_header")
            note = get_text("celtic_cross_note")
            message = f"{header}{note}"

            for card_info in cards_data:
                position = card_info['position'].capitalize()
                card_data = get_card_by_id(card_info['card_id'])
                if not card_data:
                    continue

                is_reversed = card_info['is_reversed']

                orientation = get_text("reversed") if is_reversed else get_text("upright")

                position_text = get_text("card_position_format", 
                                        position=position, 
                                        name=card_data['name'], 
                                        orientation=orientation)
                message += position_text

            footer = get_text("celtic_cross_footer")
            message += footer

        else:
            message = get_text("error_invalid_layout")

    # Отправляем сообщение
    if message:
        await query.edit_message_text(
            message,
            parse_mode="Markdown"
        )

        return ConversationHandler.END

def get_card_by_id(card_id: int) -> Optional[Dict]:
    """Получение карты по ID."""
    from dynamo_tarot_data import get_card_by_id as get_card
    return get_card(card_id)

async def process_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ввода имени пользователя."""
    user = update.effective_user
    name = update.message.text.strip()

    # Сохраняем имя в контексте для последующего использования
    context.user_data['display_name'] = name

    # Создаем клавиатуру для выбора пола
    keyboard = [
        [InlineKeyboardButton("Мужчина", callback_data="gender_male")],
        [InlineKeyboardButton("Женщина", callback_data="gender_female")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Приятно познакомиться, {name}! Теперь, пожалуйста, выбери свой пол:",
        reply_markup=reply_markup
    )

    return ASKING_GENDER

async def process_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка выбора пола пользователя."""
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    gender = "male" if query.data == "gender_male" else "female"
    display_name = context.user_data.get('display_name', user.first_name)

    # Сохраняем информацию в базе данных
    try:
        user_model = UserModel.get(user.id)
        user_model.display_name = display_name
        user_model.gender = gender
        user_model.onboarding_completed = True
        user_model.save()

        logger.info(f"Онбординг завершен для пользователя {user.id}: имя={display_name}, пол={gender}")
    except Exception as e:
        logger.error(f"Ошибка при сохранении данных онбординга: {e}")

    # Создаем клавиатуру для основного меню
    keyboard = []

    # Добавляем кнопку карты дня, если она видима
    daily_button_text = get_button_text("daily_button")
    if daily_button_text:
        keyboard.append([InlineKeyboardButton(daily_button_text, callback_data="daily")])

    # Добавляем кнопку индивидуального расклада
    custom_button_text = get_button_text("custom_button")
    if custom_button_text:
        keyboard.append([InlineKeyboardButton(custom_button_text, callback_data="custom")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    # Формируем приветственное сообщение
    greeting_text = get_text("start_greeting", user_first_name=display_name)
    choose_option = get_text("choose_option")

    # Обновляем сообщение с выбором пола на приветственное сообщение
    await query.edit_message_text(
        f"Спасибо! Данные сохранены.\n\n{greeting_text}\n\n{choose_option}",
        reply_markup=reply_markup
    )

    return CHOOSING_LAYOUT

async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /history."""
    user = update.effective_user

    # Получаем историю чтений пользователя
    readings = get_user_reading_history(user.id)

    if not readings:
        await update.message.reply_text(
            get_text("history_empty")
        )
        return

    message = get_text("history_header")

    for i, reading in enumerate(readings, 1):
        # Получаем название расклада
        layout_key = f"layout_{reading['layout_type']}"
        layout_name = get_text(layout_key)

        # Форматируем дату в читаемый формат
        date_str = reading['timestamp'].strftime("%Y-%m-%d %H:%M")

        entry_text = get_text("history_entry_format", 
                             num=i, 
                             layout=layout_name, 
                             date=date_str)
        message += entry_text

        if i >= 10:  # Limit to 10 readings
            break

    await update.message.reply_text(
        message,
        parse_mode="Markdown"
    )

def get_handlers():
    """Получение всех обработчиков команд."""
    # Основной обработчик для команды /start
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start_command)],
        states={
            ASKING_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_name)],
            ASKING_GENDER: [CallbackQueryHandler(process_gender, pattern=r"^gender_")],
            CHOOSING_LAYOUT: [CallbackQueryHandler(button_handler)]
        },
        fallbacks=[CommandHandler("start", start_command)],
        per_chat=True
    )

    # Импортируем обработчики раскладов
    from complex_reading_handler import complex_reading_handler
    from advanced_layouts import advanced_layout_handler

    return [
        conv_handler,
        complex_reading_handler,  # Добавляем обработчик комплексного расклада
        advanced_layout_handler,  # Добавляем обработчик продвинутых раскладов
        CommandHandler("help", help_command),
        CommandHandler("daily", daily_command),
        CommandHandler("history", history_command),
        CallbackQueryHandler(button_handler)
    ]
