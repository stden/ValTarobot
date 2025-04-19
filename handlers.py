import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, ConversationHandler, MessageHandler
from telegram.ext.filters import COMMAND

from db import get_db_session
from models import Card, Reading, ReadingCard
from utils import (
    get_or_create_user, 
    random_card_selection,
    create_reading,
    format_card_meaning,
    check_daily_reading,
    update_daily_reading,
    get_user_history,
    format_reading_time_until_next
)
from bot_texts import get_text

logger = logging.getLogger(__name__)

# Conversation states
CHOOSING_LAYOUT = 0

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /start command."""
    logger.debug(f"Received /start command from user {update.effective_user.id}")
    user = update.effective_user
    
    with get_db_session() as session:
        db_user = get_or_create_user(session, user)
        logger.debug(f"User in database: {db_user.id} ({db_user.username})")
        
        keyboard = [
            [InlineKeyboardButton(get_text(session, "btn_ask_question"), callback_data="ask_question")],
            [InlineKeyboardButton(get_text(session, "btn_history"), callback_data="history")],
            [InlineKeyboardButton(get_text(session, "btn_subscription"), callback_data="subscription")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        greeting_text = get_text(session, "start_greeting", user_first_name=user.first_name)
        logger.debug(f"Got greeting text: {greeting_text[:20]}...")
        choose_option = get_text(session, "choose_option")
        
        logger.debug("Sending welcome message with keyboard")
        await update.message.reply_text(
            f"{greeting_text}\n\n{choose_option}",
            reply_markup=reply_markup
        )
        logger.debug("Welcome message sent successfully")
    
    return CHOOSING_LAYOUT

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /help command."""
    with get_db_session() as session:
        help_text = get_text(session, "help_text")
        
        await update.message.reply_text(
            help_text,
            parse_mode="Markdown"
        )

async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /daily command with OpenAI enhanced interpretation."""
    user = update.effective_user
    
    with get_db_session() as session:
        db_user = get_or_create_user(session, user)
        
        # Check if daily reading is available
        can_read, last_reading = check_daily_reading(session, db_user)
        
        if not can_read:
            time_until = format_reading_time_until_next(last_reading)
            await update.message.reply_text(
                get_text(session, "daily_unavailable", time_until=time_until),
                parse_mode="Markdown"
            )
            return
        
        # Сообщение о том, что бот думает
        thinking_msg = await update.message.reply_text(
            get_text(session, "openai_thinking")
        )
        
        # Create new daily reading
        reading = create_reading(session, db_user, "single")
        
        # Get the card and its orientation
        reading_card = reading.cards[0]
        card = reading_card.card
        is_reversed = reading_card.is_reversed
        
        # Update daily reading timestamp
        update_daily_reading(session, db_user)
        
        try:
            # Импортируем здесь, чтобы избежать циклических импортов
            from gpt_handler import enhance_card_meaning
            
            # Получаем базовое значение карты
            basic_meaning = card.reversed_meaning if is_reversed else card.upright_meaning
            
            # Получаем расширенное значение от OpenAI
            enhanced_meaning = enhance_card_meaning(card.name, is_reversed, basic_meaning)
            
            # Формируем сообщение
            orientation = get_text(session, "reversed") if is_reversed else get_text(session, "upright")
            header = get_text(session, "openai_daily_enhanced")
            
            message = f"{header}*{card.name}* ({orientation})\n\n{card.description}\n\n{enhanced_meaning}"
            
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
            card_text = format_card_meaning(session, card, is_reversed)
            header = get_text(session, "daily_card_header")
            message = f"{header}{card_text}"
            
            # Удаляем сообщение о том, что бот думает
            await thinking_msg.delete()
            
            await update.message.reply_text(
                message,
                parse_mode="Markdown"
            )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button presses."""
    query = update.callback_query
    await query.answer()
    
    message = ""
    with get_db_session() as session:
        if query.data == "ask_question":
            # Prompt user to ask a question
            await query.edit_message_text(get_text(session, "openai_question_prompt"))
            return
        
        elif query.data == "history":
            # Simulate /history command
            user = update.effective_user
            db_user = get_or_create_user(session, user)
            readings = get_user_history(session, db_user)
            
            if not readings:
                await query.edit_message_text(
                    get_text(session, "history_empty")
                )
                return
            
            message = get_text(session, "history_header")
            
            for i, reading in enumerate(readings, 1):
                layout_key = f"layout_{reading.layout_type}"
                layout_name = get_text(session, layout_key)
                date_str = reading.timestamp.strftime("%Y-%m-%d %H:%M")
                
                entry_text = get_text(session, "history_entry_format", num=i, layout=layout_name, date=date_str)
                message += entry_text
                
                if i >= 10:  # Limit to 10 readings
                    break
            
            await query.edit_message_text(
                message,
                parse_mode="Markdown"
            )
            return
        
        elif query.data == "subscription":
            # Handle subscription logic
            await query.edit_message_text("Функция оплаты и подписок находится в разработке.")
            return
        
        elif query.data == "daily":
            # Simulate /daily command
            context.user_data["simulate_command"] = "daily"
            await query.edit_message_text(get_text(session, "getting_daily"))
            
            # Create a new update with message for daily_command
            # This is needed because daily_command expects update.message to exist
            user = update.effective_user
            
            # Handle daily command logic here instead of calling it directly
            with get_db_session() as daily_session:
                db_user = get_or_create_user(daily_session, user)
                
                # Check if daily reading is available
                can_read, last_reading = check_daily_reading(daily_session, db_user)
                
                if not can_read:
                    time_until = format_reading_time_until_next(last_reading)
                    await query.edit_message_text(
                        get_text(daily_session, "daily_unavailable", time_until=time_until),
                        parse_mode="Markdown"
                    )
                    return
                
                # Create new daily reading
                reading = create_reading(daily_session, db_user, "single")
                
                # Get the card and its orientation
                reading_card = reading.cards[0]
                card = reading_card.card
                is_reversed = reading_card.is_reversed
                
                # Update daily reading timestamp
                update_daily_reading(daily_session, db_user)
                
                try:
                    # Import here to avoid circular imports
                    from gpt_handler import enhance_card_meaning
                    
                    # Get basic card meaning
                    basic_meaning = card.reversed_meaning if is_reversed else card.upright_meaning
                    
                    # Get enhanced meaning from OpenAI
                    enhanced_meaning = enhance_card_meaning(card.name, is_reversed, basic_meaning)
                    
                    # Format message
                    orientation = get_text(daily_session, "reversed") if is_reversed else get_text(daily_session, "upright")
                    header = get_text(daily_session, "openai_daily_enhanced")
                    
                    message = f"{header}*{card.name}* ({orientation})\n\n{card.description}\n\n{enhanced_meaning}"
                    
                    # Send result
                    await query.edit_message_text(
                        message,
                        parse_mode="Markdown"
                    )
                    
                except Exception as e:
                    logger.error(f"Error using OpenAI for daily: {str(e)}")
                    
                    # In case of error with OpenAI, send regular message
                    card_text = format_card_meaning(daily_session, card, is_reversed)
                    header = get_text(daily_session, "daily_card_header")
                    message = f"{header}{card_text}"
                    
                    await query.edit_message_text(
                        message,
                        parse_mode="Markdown"
                    )
            
            return
        
        elif query.data == "custom":
            keyboard = [
                [InlineKeyboardButton(get_text(session, "btn_one_card"), callback_data="layout_single")],
                [InlineKeyboardButton(get_text(session, "btn_three_cards"), callback_data="layout_three")],
                [InlineKeyboardButton(get_text(session, "btn_celtic_cross"), callback_data="layout_celtic")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                get_text(session, "custom_spread_prompt"),
                reply_markup=reply_markup
            )
            return CHOOSING_LAYOUT
        
        elif query.data.startswith("layout_"):
            layout_type = query.data.replace("layout_", "")
            layout_name = get_text(session, f"layout_{layout_type}")
            await query.edit_message_text(get_text(session, "preparing_reading", layout_name=layout_name))
            
            user = update.effective_user
            
            db_user = get_or_create_user(session, user)
            reading = create_reading(session, db_user, layout_type)
            
            # Format message based on layout type
            if layout_type == "single":
                reading_card = reading.cards[0]
                card = reading_card.card
                is_reversed = reading_card.is_reversed
                
                card_text = format_card_meaning(session, card, is_reversed)
                header = get_text(session, "single_card_header")
                message = f"{header}{card_text}"
            
            elif layout_type == "three":
                message = get_text(session, "three_card_header")
                
                for rc in reading.cards:
                    position = rc.position.capitalize()
                    card = rc.card
                    is_reversed = rc.is_reversed
                    
                    orientation = get_text(session, "reversed") if is_reversed else get_text(session, "upright")
                    meaning = card.reversed_meaning if is_reversed else card.upright_meaning
                    
                    position_text = get_text(session, "card_position_format", position=position, name=card.name, orientation=orientation)
                    meaning_text = get_text(session, "card_meaning_format", meaning=meaning)
                    
                    message += f"{position_text}{meaning_text}"
            
            elif layout_type == "celtic":
                header = get_text(session, "celtic_cross_header")
                note = get_text(session, "celtic_cross_note")
                message = f"{header}{note}"
                
                for rc in reading.cards:
                    position = rc.position.capitalize()
                    card = rc.card
                    is_reversed = rc.is_reversed
                    
                    orientation = get_text(session, "reversed") if is_reversed else get_text(session, "upright")
                    
                    position_text = get_text(session, "card_position_format", position=position, name=card.name, orientation=orientation)
                    message += position_text
                
                footer = get_text(session, "celtic_cross_footer")
                message += footer
            
            else:
                message = get_text(session, "error_invalid_layout")
        
    # Отправляем сообщение после выхода из контекстного менеджера
    if message:
        await query.edit_message_text(
            message,
            parse_mode="Markdown"
        )
        
        return ConversationHandler.END

async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /history command."""
    user = update.effective_user
    
    with get_db_session() as session:
        db_user = get_or_create_user(session, user)
        readings = get_user_history(session, db_user)
        
        if not readings:
            await update.message.reply_text(
                get_text(session, "history_empty")
            )
            return
        
        message = get_text(session, "history_header")
        
        for i, reading in enumerate(readings, 1):
            # Получаем название расклада
            layout_key = f"layout_{reading.layout_type}"
            layout_name = get_text(session, layout_key)
            
            # Форматируем дату в читаемый формат
            date_str = reading.timestamp.strftime("%Y-%m-%d %H:%M")
            
            entry_text = get_text(session, "history_entry_format", num=i, layout=layout_name, date=date_str)
            message += entry_text
            
            if i >= 10:  # Limit to 10 readings
                break
        
        await update.message.reply_text(
            message,
            parse_mode="Markdown"
        )

def get_handlers():
    """Get all command handlers."""
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start_command)],
        states={
            CHOOSING_LAYOUT: [CallbackQueryHandler(button_handler)]
        },
        fallbacks=[CommandHandler("start", start_command)]
    )
    
    return [
        conv_handler,
        CommandHandler("help", help_command),
        CommandHandler("daily", daily_command),
        CommandHandler("history", history_command),
        CallbackQueryHandler(button_handler)
    ]
