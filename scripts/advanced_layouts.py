"""
Модуль для обработки продвинутых раскладов Таро: Три карты, Кельтский крест и другие.
"""
import logging
import asyncio
import random
from typing import List, Dict, Any, Tuple, Optional, Union

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, ConversationHandler, CommandHandler, 
    CallbackQueryHandler, MessageHandler, filters
)
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command

from dynamo_tarot_data import get_all_cards, get_card_by_id
from dynamo_bot_texts import get_text
from dynamo_buttons import get_button_text
from scripts.gpt_handler import get_tarot_reading

# Создаем роутер для обработчиков продвинутых раскладов
# Это временное решение, пока обработчики не переписаны на aiogram
advanced_layout_router = Router()

# Регистрируем команду /advanced в роутере
# Это заглушка, которая будет выводить сообщение о том, что функционал в процессе миграции
@advanced_layout_router.message(Command("advanced"))
async def advanced_command_stub(message: Message):
    """Временная заглушка для команды /advanced, пока не завершена миграция на aiogram."""
    await message.reply(
        "🔮 Продвинутые расклады временно недоступны. "
        "Мы работаем над обновлением этой функции. "
        "Пожалуйста, попробуйте позже."
    )

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
(
    SELECT_LAYOUT,
    DRAWING_CARDS_THREE_CARD,
    DRAWING_CARDS_CELTIC_CROSS,
    GETTING_QUESTION_THREE_CARD,
    GETTING_QUESTION_CELTIC_CROSS,
) = range(5)

# Константы для callback_data
THREE_CARD_LAYOUT = "three_card_layout"
CELTIC_CROSS_LAYOUT = "celtic_cross_layout"
CANCEL_LAYOUT = "cancel_layout"
DRAW_CARD = "draw_card"
REDRAW_CARDS = "redraw_cards"
INTERPRET_CARDS = "interpret_cards"

# Описания позиций для различных раскладов
THREE_CARD_POSITIONS = ["Прошлое", "Настоящее", "Будущее"]

CELTIC_CROSS_POSITIONS = [
    "Настоящее положение", 
    "Влияние или вызов", 
    "Основа ситуации", 
    "Прошлое", 
    "Возможное будущее", 
    "Ближайшее будущее", 
    "Ваши мысли и чувства", 
    "Внешние влияния", 
    "Надежды или опасения", 
    "Конечный результат"
]

async def start_advanced_layout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Начало выбора продвинутого расклада."""
    # Очищаем данные пользователя, если они были
    context.user_data.clear()

    # Создаем кнопки для выбора типа расклада
    keyboard = [
        [InlineKeyboardButton(get_button_text("three_card_button"), callback_data=THREE_CARD_LAYOUT)],
        [InlineKeyboardButton(get_button_text("celtic_cross_button"), callback_data=CELTIC_CROSS_LAYOUT)],
        [InlineKeyboardButton(get_button_text("cancel_button"), callback_data=CANCEL_LAYOUT)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Отправляем сообщение с выбором типа расклада
    await update.message.reply_text(
        get_text("advanced_layout_welcome"),
        reply_markup=reply_markup
    )

    return SELECT_LAYOUT

async def select_layout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает выбор типа расклада."""
    query = update.callback_query
    await query.answer()

    callback_data = query.data

    if callback_data == CANCEL_LAYOUT:
        await query.edit_message_text(get_text("layout_cancelled"))
        return ConversationHandler.END

    elif callback_data == THREE_CARD_LAYOUT:
        # Сохраняем тип расклада в данных пользователя
        context.user_data["layout_type"] = "three_card"
        context.user_data["positions"] = THREE_CARD_POSITIONS

        # Запрашиваем вопрос пользователя
        await query.edit_message_text(get_text("three_card_question"))

        return GETTING_QUESTION_THREE_CARD

    elif callback_data == CELTIC_CROSS_LAYOUT:
        # Сохраняем тип расклада в данных пользователя
        context.user_data["layout_type"] = "celtic_cross"
        context.user_data["positions"] = CELTIC_CROSS_POSITIONS

        # Запрашиваем вопрос пользователя
        await query.edit_message_text(get_text("celtic_cross_question"))

        return GETTING_QUESTION_CELTIC_CROSS

    # Обязательно возвращаем состояние в случае неизвестной команды
    return SELECT_LAYOUT

async def process_three_card_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает вопрос для расклада 'Три карты'."""
    # Сохраняем вопрос пользователя
    question = update.message.text
    context.user_data["question"] = question

    # Сообщаем о начале расклада
    message = await update.message.reply_text(
        get_text("three_card_start")
    )

    # Эмуляция тасования колоды
    await asyncio.sleep(1.5)

    # Получаем все карты
    all_cards = get_all_cards()

    # Проверяем, что карты получены
    if not all_cards:
        await update.message.reply_text(
            get_text("cards_error")
        )
        return ConversationHandler.END

    # Перемешиваем колоду и выбираем 3 карты
    random.shuffle(all_cards)
    selected_cards = all_cards[:3]

    # Сохраняем выбранные карты в данных пользователя
    context.user_data["cards"] = [
        {
            "id": card.key,
            "name": card.name,
            "position": position,
            "meaning": card.upright_meaning if random.random() > 0.3 else card.reversed_meaning,
            "reversed": random.random() > 0.7,  # 30% шанс, что карта перевернута
        } 
        for card, position in zip(selected_cards, THREE_CARD_POSITIONS)
    ]

    # Формируем тексты с картами
    card_texts = []
    for i, card_data in enumerate(context.user_data["cards"]):
        reversed_text = " (Перевернута)" if card_data["reversed"] else ""
        card_texts.append(f"{i+1}. {card_data['position']}: {card_data['name']}{reversed_text}")

    # Создаем кнопки для действий с раскладом
    keyboard = [
        [InlineKeyboardButton(get_button_text("redraw_button"), callback_data=REDRAW_CARDS)],
        [InlineKeyboardButton(get_button_text("interpret_button"), callback_data=INTERPRET_CARDS)],
        [InlineKeyboardButton(get_button_text("cancel_button"), callback_data=CANCEL_LAYOUT)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Отправляем результат расклада
    await message.edit_text(
        get_text("three_card_result").format(
            question=question,
            cards="\n".join(card_texts)
        ),
        reply_markup=reply_markup
    )

    return DRAWING_CARDS_THREE_CARD

async def process_celtic_cross_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает вопрос для расклада 'Кельтский крест'."""
    # Сохраняем вопрос пользователя
    question = update.message.text
    context.user_data["question"] = question

    # Сообщаем о начале расклада
    message = await update.message.reply_text(
        get_text("celtic_cross_start")
    )

    # Эмуляция тасования колоды
    await asyncio.sleep(2)

    # Получаем все карты
    all_cards = get_all_cards()

    # Проверяем, что карты получены
    if not all_cards:
        await update.message.reply_text(
            get_text("cards_error")
        )
        return ConversationHandler.END

    # Перемешиваем колоду и выбираем 10 карт
    random.shuffle(all_cards)
    selected_cards = all_cards[:10]

    # Сохраняем выбранные карты в данных пользователя
    context.user_data["cards"] = [
        {
            "id": card.key,
            "name": card.name,
            "position": position,
            "meaning": card.upright_meaning if random.random() > 0.3 else card.reversed_meaning,
            "reversed": random.random() > 0.7,  # 30% шанс, что карта перевернута
        } 
        for card, position in zip(selected_cards, CELTIC_CROSS_POSITIONS)
    ]

    # Формируем тексты с картами (первые 5 карт)
    card_texts_first = []
    for i, card_data in enumerate(context.user_data["cards"][:5]):
        reversed_text = " (Перевернута)" if card_data["reversed"] else ""
        card_texts_first.append(f"{i+1}. {card_data['position']}: {card_data['name']}{reversed_text}")

    # Формируем тексты с картами (остальные 5 карт)
    card_texts_second = []
    for i, card_data in enumerate(context.user_data["cards"][5:], 6):
        reversed_text = " (Перевернута)" if card_data["reversed"] else ""
        card_texts_second.append(f"{i}. {card_data['position']}: {card_data['name']}{reversed_text}")

    # Создаем кнопки для действий с раскладом
    keyboard = [
        [InlineKeyboardButton(get_button_text("redraw_button"), callback_data=REDRAW_CARDS)],
        [InlineKeyboardButton(get_button_text("interpret_button"), callback_data=INTERPRET_CARDS)],
        [InlineKeyboardButton(get_button_text("cancel_button"), callback_data=CANCEL_LAYOUT)]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Отправляем результат расклада
    await message.edit_text(
        get_text("celtic_cross_result").format(
            question=question,
            cards_first="\n".join(card_texts_first),
            cards_second="\n".join(card_texts_second)
        ),
        reply_markup=reply_markup
    )

    return DRAWING_CARDS_CELTIC_CROSS

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает нажатия кнопок."""
    query = update.callback_query
    await query.answer()

    callback_data = query.data

    if callback_data == CANCEL_LAYOUT:
        await query.edit_message_text(get_text("layout_cancelled"))
        return ConversationHandler.END

    elif callback_data == REDRAW_CARDS:
        # Перенаправляем на повторный выбор типа расклада
        await query.edit_message_text(get_text("layout_redraw"))

        # Создаем кнопки для выбора типа расклада
        keyboard = [
            [InlineKeyboardButton(get_button_text("three_card_button"), callback_data=THREE_CARD_LAYOUT)],
            [InlineKeyboardButton(get_button_text("celtic_cross_button"), callback_data=CELTIC_CROSS_LAYOUT)],
            [InlineKeyboardButton(get_button_text("cancel_button"), callback_data=CANCEL_LAYOUT)]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            get_text("advanced_layout_welcome"),
            reply_markup=reply_markup
        )

        return SELECT_LAYOUT

    elif callback_data == INTERPRET_CARDS:
        # Отправляем сообщение о начале интерпретации
        await query.edit_message_text(get_text("interpret_start"))

        # Проверяем, что у нас есть все необходимые данные
        if "cards" not in context.user_data or "question" not in context.user_data:
            await query.message.reply_text(get_text("interpret_error"))
            return ConversationHandler.END

        # Получаем данные для интерпретации
        cards = context.user_data["cards"]
        question = context.user_data["question"]
        layout_type = context.user_data["layout_type"]

        # Формируем запрос для OpenAI с картами и их позициями
        if layout_type == "three_card":
            prompt = get_text("three_card_prompt")
        else:  # celtic_cross
            prompt = get_text("celtic_cross_prompt")

        # Формируем строки с картами для промпта
        card_texts = []
        for card in cards:
            reversed_text = " (Перевернута)" if card["reversed"] else ""
            card_texts.append(f"{card['position']}: {card['name']}{reversed_text}")

        # Формируем финальный промпт
        formatted_prompt = prompt.format(
            question=question,
            cards="\n".join(card_texts)
        )

        try:
            # Получаем интерпретацию от OpenAI
            interpretation = await get_tarot_reading(formatted_prompt)

            # Проверяем, что интерпретация не пустая
            if not interpretation:
                raise Exception("Получена пустая интерпретация от API")

            # Добавляем эмодзи для украшения
            decorated_interpretation = f"🔮 **Интерпретация расклада**\n\n{interpretation}"

            # Отправляем интерпретацию пользователю (может потребоваться несколько сообщений из-за лимита)
            if len(decorated_interpretation) <= 4096:
                await query.message.reply_text(decorated_interpretation)
            else:
                # Разбиваем на части по ~4000 символов
                parts = [decorated_interpretation[i:i+4000] for i in range(0, len(decorated_interpretation), 4000)]

                # Отправляем первую часть с заголовком
                await query.message.reply_text(parts[0])

                # Отправляем остальные части
                for part in parts[1:]:
                    await query.message.reply_text(part)

            # Создаем кнопки для следующих действий
            keyboard = [
                [InlineKeyboardButton(get_button_text("new_layout_button"), callback_data=THREE_CARD_LAYOUT)],
                [InlineKeyboardButton(get_button_text("end_button"), callback_data=CANCEL_LAYOUT)]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.message.reply_text(
                get_text("interpret_complete"),
                reply_markup=reply_markup
            )

            return SELECT_LAYOUT

        except Exception as e:
            logger.error(f"Ошибка при получении интерпретации: {e}")
            await query.message.reply_text(
                get_text("interpret_error")
            )
            return ConversationHandler.END

    # Обязательно возвращаем состояние в случае неизвестной команды
    return SELECT_LAYOUT

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отменяет расклад и очищает данные."""
    user = update.message.from_user
    logger.info(f"Пользователь {user.id} отменил расклад")

    await update.message.reply_text(
        get_text("layout_cancelled")
    )

    # Очищаем данные пользователя
    context.user_data.clear()

    return ConversationHandler.END

# Создаем ConversationHandler для обработки различных раскладов
advanced_layout_handler = ConversationHandler(
    entry_points=[CommandHandler("advanced", start_advanced_layout)],
    states={
        SELECT_LAYOUT: [
            CallbackQueryHandler(select_layout, pattern="^(three_card_layout|celtic_cross_layout|cancel_layout)$")
        ],
        GETTING_QUESTION_THREE_CARD: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, process_three_card_question)
        ],
        GETTING_QUESTION_CELTIC_CROSS: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, process_celtic_cross_question)
        ],
        DRAWING_CARDS_THREE_CARD: [
            CallbackQueryHandler(button_handler, pattern="^(redraw_cards|interpret_cards|cancel_layout)$")
        ],
        DRAWING_CARDS_CELTIC_CROSS: [
            CallbackQueryHandler(button_handler, pattern="^(redraw_cards|interpret_cards|cancel_layout)$")
        ]
    },
    fallbacks=[CommandHandler("cancel", cancel)],
    per_chat=True,
    per_message=True
)
