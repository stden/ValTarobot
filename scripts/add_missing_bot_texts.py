#!/usr/bin/env python3
"""
Скрипт для добавления недостающих текстов в таблицу TarotBot-BotTexts.
Исправляет предупреждения "Missing text".
"""
import argparse
import logging

from dynamo_models import BotTextModel

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Недостающие тексты и их содержимое
MISSING_TEXTS = {
    # Общие форматы для отображения карт
    "card_meaning_format": "✨ *Значение*: {meaning}",
    "card_position_format": "📍 *Позиция*: {position}",
    "reversed": "🔄 Перевёрнутое",
    "upright": "⬆️ Прямое",

    # Текст для карты дня
    "getting_daily": "🔮 Гадаю на картах... Ваша карта дня уже в пути!",
    "daily_unavailable": "⚠️ Вы уже получили карту дня сегодня. Новая карта будет доступна через {time_until}. Хотите получить расширенное толкование сегодняшней карты?",
    "daily_unavailable_unknown": "😔 *Упс!* Кажется, произошла ошибка с проверкой доступности карты дня. Попробуйте позже или обратитесь в поддержку.",

    # Тексты для раскладов
    "three_card_header": "🃏🃏🃏 *Расклад на трёх картах*\nЭтот расклад показывает ваше прошлое, настоящее и будущее.",

    # Комплексный расклад
    "complex_welcome": "🧙‍♀️ *Комплексный расклад*\n\nЭтот расклад поможет получить глубокое понимание вашей ситуации с аналитическим подходом. Я задам вам несколько вопросов, чтобы максимально точно сформировать прогноз.",
    "complex_situation_prompt": "🔍 Пожалуйста, детально опишите ситуацию, по которой вы хотите получить глубокий анализ. Чем больше деталей, тем точнее будет расклад!",
    "complex_refining": "🧠 Анализирую вашу ситуацию и формирую ключевые вопросы...",
    "complex_questions_preview": "📝 На основе вашего описания, я подготовил(а) следующие вопросы для расклада:\n\n{questions}\n\nВы согласны с этими вопросами?",
    "complex_drawing": "🃏 Тасую колоду и выбираю карты для вашего комплексного расклада...",
    "complex_interpretation": "✨ *Готово!* Вот результаты вашего комплексного расклада:\n\n{interpretation}",
    "complex_cancel": "❌ Комплексный расклад отменён. Вы можете начать новый расклад в любой момент.",
    "complex_confirmation": "⚠️ Комплексный расклад требует времени и внимания. Готовы ли вы продолжить?",
}

# Описания для добавляемых текстов
TEXT_DESCRIPTIONS = {
    "card_meaning_format": "Формат для отображения значения карты",
    "card_position_format": "Формат для отображения позиции карты в раскладе",
    "reversed": "Текст для обозначения перевернутого положения карты",
    "upright": "Текст для обозначения прямого положения карты",
    "getting_daily": "Сообщение в процессе получения карты дня",
    "daily_unavailable": "Сообщение о недоступности карты дня с указанием времени до следующей доступности",
    "daily_unavailable_unknown": "Сообщение при ошибке с проверкой доступности карты дня",
    "three_card_header": "Заголовок для расклада с тремя картами",
    "complex_welcome": "Приветственное сообщение для комплексного расклада",
    "complex_situation_prompt": "Запрос на описание ситуации для комплексного расклада",
    "complex_refining": "Сообщение о формировании вопросов для комплексного расклада",
    "complex_questions_preview": "Предварительный показ вопросов для комплексного расклада",
    "complex_drawing": "Сообщение в процессе выбора карт для комплексного расклада",
    "complex_interpretation": "Описание интерпретации для комплексного расклада",
    "complex_cancel": "Сообщение при отмене комплексного расклада",
    "complex_confirmation": "Запрос подтверждения перед началом комплексного расклада",
}

def add_missing_texts():
    """Добавляет недостающие тексты в таблицу BotTexts."""
    logger.info("Начало добавления недостающих текстов бота")

    # Счетчики для статистики
    added_count = 0
    skipped_count = 0
    error_count = 0

    # Добавляем тексты
    for key, text in MISSING_TEXTS.items():
        try:
            # Проверяем, существует ли уже такой ключ
            try:
                existing_text = BotTextModel.get(key)
                logger.debug(f"Пропуск ключа '{key}': текст уже существует")
                skipped_count += 1

                # Обновляем описание, если оно отсутствует
                if not existing_text.description and key in TEXT_DESCRIPTIONS:
                    existing_text.description = TEXT_DESCRIPTIONS[key]
                    existing_text.save()
                    logger.info(f"Обновлено описание для существующего ключа '{key}'")

                continue
            except BotTextModel.DoesNotExist:
                pass

            # Создаем новый текст
            new_text = BotTextModel(
                key=key,
                text=text,
                description=TEXT_DESCRIPTIONS.get(key, "")
            )
            new_text.save()
            logger.info(f"Добавлен новый текст для ключа '{key}'")
            added_count += 1

        except Exception as e:
            logger.error(f"Ошибка при добавлении текста для ключа '{key}': {e}")
            error_count += 1

    # Выводим итоговую статистику
    logger.info(f"Добавление текстов завершено. Результаты:")
    logger.info(f"  - Добавлено новых текстов: {added_count}")
    logger.info(f"  - Пропущено (уже существуют): {skipped_count}")
    logger.info(f"  - Ошибки при добавлении: {error_count}")

    return True

def get_existing_texts():
    """Получает список существующих ключей в таблице."""
    try:
        all_texts = list(BotTextModel.scan())
        existing_keys = [text.key for text in all_texts]

        logger.info(f"Найдено {len(existing_keys)} существующих ключей")

        return existing_keys
    except Exception as e:
        logger.error(f"Ошибка при получении существующих ключей: {e}")
        return []

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description='Добавление недостающих текстов бота')
    parser.add_argument('--list', action='store_true', help='Вывести список существующих ключей')
    parser.add_argument('--add', action='store_true', help='Добавить недостающие тексты')

    args = parser.parse_args()

    if args.list:
        get_existing_texts()
    elif args.add:
        add_missing_texts()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
