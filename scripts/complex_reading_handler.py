"""
Обработчик для комплексного расклада Таро с аналитическими вопросами.
"""

import logging
import random
from typing import Dict, List, Any, Optional, Tuple, Union
import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, ConversationHandler, CommandHandler, 
    MessageHandler, filters, CallbackQueryHandler
)
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from dynamo_models import UserModel, CardModel, ReadingModel
from scripts.gpt_handler import generate_response
from dynamo_tarot_data import get_random_card
from dynamo_bot_texts import get_text
from dynamo_buttons import get_button_text

# Создаем роутер для обработчиков комплексного расклада
# Это временное решение, пока обработчики не переписаны на aiogram
complex_reading_router = Router()

# Регистрируем команду /complex в роутере
# Это заглушка, которая будет выводить сообщение о том, что функционал в процессе миграции
@complex_reading_router.message(Command("complex"))
async def complex_command_stub(message: Message):
    """Временная заглушка для команды /complex, пока не завершена миграция на aiogram."""
    await message.reply(
        "🔮 Комплексный расклад временно недоступен. "
        "Мы работаем над обновлением этой функции. "
        "Пожалуйста, попробуйте позже."
    )

# Константы для состояний ConversationHandler
DESCRIBE_SITUATION = 0
CONFIRM_QUESTIONS = 1
REFINE_QUESTIONS = 2
CHOOSE_CARDS_METHOD = 3
DRAW_CARDS = 4
SHOW_READING = 5

# Максимальное число уточнений вопросов
MAX_REFINEMENTS = 5

# Настройка логирования
logger = logging.getLogger(__name__)

# Функция для форматирования вопросов и карт
def format_questions_and_cards(questions: List[str], cards: List[Dict[str, Any]]) -> str:
    """
    Форматирует вопросы и соответствующие карты для передачи в промпт.

    Args:
        questions: Список вопросов
        cards: Список словарей с информацией о картах

    Returns:
        str: Форматированная строка с вопросами и картами
    """
    result = []
    for i, (question, card) in enumerate(zip(questions, cards)):
        position = "перевернутом" if card["is_reversed"] else "прямом"
        result.append(f"Вопрос {i+1}: {question}\nКарта: {card['name']} в {position} положении")

    return "\n\n".join(result)

# Обработчики команд
async def start_complex_reading(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало комплексного расклада."""
    user = update.effective_user

    # Создаем или получаем пользователя в базе данных
    telegram_id = user.id
    user_data = UserModel.get_or_create(
        telegram_id=telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )

    # Проверяем, доступно ли пользователю ежедневное чтение
    if user_data and not user_data.can_read_daily:
        await update.message.reply_text(
            "🔮 Ты уже делал расклад сегодня. Возвращайся завтра или оформи подписку для неограниченных раскладов!"
        )
        return ConversationHandler.END

    # Если user_data не удалось получить, разрешаем продолжить
    if not user_data:
        logger.warning(f"Не удалось получить данные пользователя {telegram_id}")
        # Просто продолжаем выполнение без проверки

    # Инициализируем данные для расклада
    context.user_data['complex_reading'] = {
        'user_id': telegram_id,
        'refinement_count': 0,
        'questions': [],
        'cards': []
    }

    await update.message.reply_text(
        "🔮 Привет! Я помогу тебе с комплексным раскладом Таро.\n\n"
        "Опиши свою ситуацию или вопрос как можно подробнее, "
        "и я сформулирую точные вопросы для расклада."
    )

    return DESCRIBE_SITUATION

async def process_situation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка описания ситуации."""
    situation = update.message.text

    # Сохраняем ситуацию в контексте
    context.user_data['complex_reading']['situation'] = situation

    # Отправляем сообщение о том, что бот думает
    thinking_message = await update.message.reply_text("🔮 Анализирую твою ситуацию, формулирую вопросы...")

    try:
        # Используем OpenAI для генерации вопросов на основе ситуации
        questions_text = generate_response(
            prompt="",
            prompt_id="formulate_questions",
            context=None,
            max_tokens=None,
            temperature=None,
            situation=situation
        )

        # Парсим вопросы из текста (простой способ - предполагаем, что каждый вопрос в новой строке и начинается с цифры)
        questions = []
        for line in questions_text.split('\n'):
            line = line.strip()
            if line and any(line.startswith(f"{i}") for i in range(1, 10)):
                # Убираем префикс номера и эмодзи, оставляя сам вопрос
                question = line.split(':', 1)[-1].strip() if ':' in line else line
                # Удаляем все цифры в начале строки
                while question and question[0].isdigit():
                    question = question[1:].strip()
                # Удаляем эмодзи (простой подход)
                for emoji in ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔮', '🔍', '💫', '✨', '💭']:
                    question = question.replace(emoji, '').strip()
                questions.append(question)

        # Сохраняем вопросы в контексте
        context.user_data['complex_reading']['questions'] = questions

        # Создаем разметку для подтверждения/уточнения вопросов
        keyboard = [
            [InlineKeyboardButton(get_button_text("confirm_questions_button"), callback_data="confirm_questions")],
            [InlineKeyboardButton(get_button_text("refine_questions_button"), callback_data="refine_questions")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Отправляем вопросы пользователю для подтверждения
        await thinking_message.delete()
        await update.message.reply_text(
            f"🔮 Я сформулировала для тебя следующие вопросы:\n\n{questions_text}\n\n"
            "Подтверди вопросы или предложи уточнения.",
            reply_markup=reply_markup
        )

        return CONFIRM_QUESTIONS

    except Exception as e:
        logger.error(f"Ошибка при генерации вопросов: {e}")
        await thinking_message.delete()
        await update.message.reply_text(
            "😔 Извини, возникла ошибка при анализе твоей ситуации. Попробуй еще раз, описав ситуацию немного иначе."
        )
        return DESCRIBE_SITUATION

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатия кнопок."""
    query = update.callback_query
    await query.answer()

    if query.data == "confirm_questions":
        keyboard = [
            [InlineKeyboardButton("🎴 Вытянуть карты автоматически", callback_data="auto_cards")],
            [InlineKeyboardButton("🔮 Ввести свои карты", callback_data="manual_cards")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            text="✅ Отлично! Вопросы подтверждены.\n\n"
                 "Выбери способ получения карт:",
            reply_markup=reply_markup
        )
        return CHOOSE_CARDS_METHOD

    elif query.data == "refine_questions":
        # Проверяем количество уточнений
        if context.user_data['complex_reading'].get('refinement_count', 0) >= MAX_REFINEMENTS:
            await query.edit_message_text(
                text="⚠️ Ты уже использовал максимальное количество уточнений.\n"
                     "Пожалуйста, подтверди текущие вопросы или начни заново."
            )
            # Создаем клавиатуру только с кнопкой подтверждения
            keyboard = [[InlineKeyboardButton(get_button_text("confirm_questions_button"), callback_data="confirm_questions")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(
                "Выбери действие:",
                reply_markup=reply_markup
            )
            return CONFIRM_QUESTIONS

        await query.edit_message_text(
            text="🔄 Напиши, как ты хочешь уточнить или изменить вопросы.\n"
                 "Например, конкретизируй области, которые тебя интересуют, "
                 "или предложи новые формулировки."
        )
        return REFINE_QUESTIONS

    elif query.data == "auto_cards":
        # Вытягиваем карты автоматически для каждого вопроса
        questions = context.user_data['complex_reading']['questions']
        cards = []

        for _ in questions:
            card_data, is_reversed = get_random_card()
            cards.append({
                'id': card_data['id'],
                'name': card_data['name'],
                'is_reversed': is_reversed,
                'meaning': card_data['reversed_meaning'] if is_reversed else card_data['upright_meaning']
            })

        # Сохраняем карты в контексте
        context.user_data['complex_reading']['cards'] = cards

        # Отправляем сообщение о вытянутых картах
        cards_message = "🎴 Вот карты, которые выпали для твоих вопросов:\n\n"
        for i, (question, card) in enumerate(zip(questions, cards)):
            position = "перевёрнутом" if card['is_reversed'] else "прямом"
            cards_message += f"{i+1}. Вопрос: {question}\n   Карта: {card['name']} ({position} положении)\n\n"

        await query.edit_message_text(text=cards_message)

        # Отправляем сообщение о подготовке интерпретации
        interpretation_message = await query.message.reply_text("🔮 Готовлю детальную интерпретацию расклада...")

        try:
            # Форматируем вопросы и карты для передачи в промпт
            questions_and_cards = format_questions_and_cards(questions, cards)

            # Получаем интерпретацию с помощью OpenAI
            interpretation = generate_response(
                prompt="",
                prompt_id="interpret_complex_reading",
                context=None,
                max_tokens=None,
                temperature=None,
                questions_and_cards=questions_and_cards
            )

            # Разбиваем интерпретацию на части, если она слишком длинная
            max_message_length = 4000
            interpretation_parts = [interpretation[i:i+max_message_length] 
                                   for i in range(0, len(interpretation), max_message_length)]

            # Отправляем интерпретацию пользователю
            await interpretation_message.delete()

            await query.message.reply_text("🔮 Вот твой детальный расклад:")
            for part in interpretation_parts:
                await query.message.reply_text(part)

            # Сохраняем чтение в базе данных
            reading_id = ReadingModel.create_reading(
                telegram_id=context.user_data['complex_reading']['user_id'],
                layout_type="complex",
                cards=[{
                    'card_id': card['id'],
                    'name': card['name'],
                    'position': f"Вопрос {i+1}",
                    'is_reversed': card['is_reversed']
                } for i, card in enumerate(cards)],
                question=context.user_data['complex_reading']['situation'],
                interpretation=interpretation
            )

            # Очищаем данные расклада из контекста
            context.user_data.pop('complex_reading', None)

            # Отправляем заключительное сообщение
            keyboard = [[InlineKeyboardButton("🔮 Новый расклад", callback_data="new_reading")]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.message.reply_text(
                "✨ Расклад завершен! Надеюсь, моя интерпретация помогла тебе.\n"
                "Хочешь сделать еще один расклад?",
                reply_markup=reply_markup
            )

            return ConversationHandler.END

        except Exception as e:
            logger.error(f"Ошибка при интерпретации расклада: {e}")
            await interpretation_message.delete()
            await query.message.reply_text(
                "😔 Извини, возникла ошибка при интерпретации расклада. "
                "Пожалуйста, попробуй еще раз позже."
            )
            return ConversationHandler.END

    elif query.data == "manual_cards":
        await query.edit_message_text(
            text="🔮 Эта функция пока находится в разработке.\n"
                 "Пожалуйста, выбери автоматическое вытягивание карт."
        )
        # Возвращаем пользователя к выбору метода карт
        keyboard = [
            [InlineKeyboardButton("🎴 Вытянуть карты автоматически", callback_data="auto_cards")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(
            "Выбери метод получения карт:",
            reply_markup=reply_markup
        )
        return CHOOSE_CARDS_METHOD

    elif query.data == "new_reading":
        # Перезапуск процесса расклада
        await query.edit_message_text(
            text="🔮 Давай сделаем новый расклад! Опиши свою ситуацию или вопрос как можно подробнее."
        )
        return DESCRIBE_SITUATION

    return ConversationHandler.END

async def process_question_refinement(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка уточнений пользователя к вопросам."""
    user_refinements = update.message.text

    # Увеличиваем счетчик уточнений
    context.user_data['complex_reading']['refinement_count'] = context.user_data['complex_reading'].get('refinement_count', 0) + 1

    # Отправляем сообщение о том, что бот думает
    thinking_message = await update.message.reply_text("🔮 Обрабатываю твои уточнения...")

    try:
        # Получаем исходные вопросы в виде строки
        original_questions = "\n".join([f"{i+1}. {q}" for i, q in enumerate(context.user_data['complex_reading']['questions'])])

        # Используем OpenAI для обновления вопросов на основе уточнений пользователя
        refined_questions_text = generate_response(
            prompt="",
            prompt_id="refine_questions",
            context=None,
            max_tokens=None,
            temperature=None,
            original_questions=original_questions,
            user_refinements=user_refinements
        )

        # Парсим обновленные вопросы из текста
        refined_questions = []
        for line in refined_questions_text.split('\n'):
            line = line.strip()
            if line and any(line.startswith(f"{i}") for i in range(1, 10)):
                # Убираем префикс номера и эмодзи, оставляя сам вопрос
                question = line.split(':', 1)[-1].strip() if ':' in line else line
                # Удаляем все цифры в начале строки
                while question and question[0].isdigit():
                    question = question[1:].strip()
                # Удаляем эмодзи (простой подход)
                for emoji in ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔮', '🔍', '💫', '✨', '💭']:
                    question = question.replace(emoji, '').strip()
                refined_questions.append(question)

        # Обновляем вопросы в контексте
        context.user_data['complex_reading']['questions'] = refined_questions

        # Создаем разметку для подтверждения/уточнения вопросов
        keyboard = [
            [InlineKeyboardButton(get_button_text("confirm_questions_button"), callback_data="confirm_questions")],
            [InlineKeyboardButton(get_button_text("refine_questions_button"), callback_data="refine_questions")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Отправляем обновленные вопросы пользователю для подтверждения
        await thinking_message.delete()
        await update.message.reply_text(
            f"🔮 Вот обновленные вопросы:\n\n{refined_questions_text}\n\n"
            "Подтверди вопросы или предложи дополнительные уточнения."
            f"(Осталось уточнений: {MAX_REFINEMENTS - context.user_data['complex_reading']['refinement_count']})",
            reply_markup=reply_markup
        )

        return CONFIRM_QUESTIONS

    except Exception as e:
        logger.error(f"Ошибка при обновлении вопросов: {e}")
        await thinking_message.delete()
        await update.message.reply_text(
            "😔 Извини, возникла ошибка при обработке уточнений. Попробуй еще раз, используя более простые формулировки."
        )
        return REFINE_QUESTIONS

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена расклада и очистка данных."""
    context.user_data.pop('complex_reading', None)

    await update.message.reply_text(
        "❌ Расклад отменен. Если захочешь начать снова, используй команду /complex."
    )

    return ConversationHandler.END

# Создание ConversationHandler для комплексного расклада
complex_reading_handler = ConversationHandler(
    entry_points=[CommandHandler("complex", start_complex_reading)],
    states={
        DESCRIBE_SITUATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_situation)],
        CONFIRM_QUESTIONS: [CallbackQueryHandler(button_handler, pattern=r".*")],
        REFINE_QUESTIONS: [MessageHandler(filters.TEXT & ~filters.COMMAND, process_question_refinement)],
        CHOOSE_CARDS_METHOD: [CallbackQueryHandler(button_handler, pattern=r".*")],
        DRAW_CARDS: [CallbackQueryHandler(button_handler, pattern=r".*")],
        SHOW_READING: [CallbackQueryHandler(button_handler, pattern=r".*")]
    },
    fallbacks=[CommandHandler("cancel", cancel)],
    per_chat=True,
    per_message=True
)
