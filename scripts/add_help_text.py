"""
Скрипт для добавления или обновления текста справки в таблицу BotTexts.
"""
import logging

# Импортируем модели из проекта
from dynamo_models import BotTextModel

# Настройка логирования
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def add_help_text():
    """Добавляет или обновляет текст справки."""
    try:
        # Текст справки с форматированием HTML
        help_text = """
Я бот для гадания на картах Таро 🔮 Вот что я умею:

• <b>/start</b> - Начать диалог с ботом
• <b>/help</b> - Показать это сообщение
• <b>/daily</b> - Получить карту дня
• <b>/history</b> - Посмотреть историю ваших раскладов
• <b>/complex</b> - Заказать комплексный расклад с подробным анализом
• <b>/advanced</b> - Специальные расклады (Три карты, Кельтский крест)

Просто нажмите на команду или используйте кнопки меню для навигации! ✨
        """

        # Проверяем существование текста
        try:
            # Проверяем существует ли уже такой текст
            existing_text = BotTextModel.get("help_text")
            # Если существует, обновляем
            existing_text.text = help_text
            existing_text.description = "Текст справки для команды /help"
            existing_text.save()
            logger.info("Обновлен текст справки")
        except BotTextModel.DoesNotExist:
            # Если не существует, создаем новый
            new_text = BotTextModel(
                key="help_text",
                text=help_text,
                description="Текст справки для команды /help"
            )
            new_text.save()
            logger.info("Добавлен новый текст справки")
        except Exception as e:
            logger.error(f"Ошибка при обработке текста справки: {e}")

        logger.info("Текст справки успешно обновлен")
        
    except Exception as e:
        logger.error(f"Ошибка при добавлении текста справки: {e}")

if __name__ == "__main__":
    add_help_text()