#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для добавления текстов для кельтского креста и других недостающих элементов,
используя существующую модель BotTextModel.
"""

import logging
from dynamo_models import BotTextModel

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Тексты для добавления
MISSING_TEXTS = {
    # Тексты для выбора раскладов
    "choose_option": "📋 Выбери тип расклада или действие:",
    "btn_daily": "🌞 Карта дня",
    "btn_custom": "🔮 Индивидуальный расклад",
    
    # Тексты для типов раскладов
    "layout_single": "🃏 Расклад на одной карте\nЭтот простой расклад поможет получить быстрый ответ на ваш вопрос.",
    "layout_three": "🃏🃏🃏 Расклад на трёх картах\nЭтот расклад показывает ваше прошлое, настоящее и будущее.",
    "layout_celtic": "✝️ Кельтский крест\nКлассический расклад из 10 карт, который даёт глубокое понимание ситуации.",
    
    # Тексты для процесса гадания
    "preparing_reading": "🧿 Подготавливаю расклад... Тасую колоду и выбираю карты для вас.",
    
    # Тексты для позиций карт в кельтском кресте
    "celtic_position_1": "1. Текущая ситуация",
    "celtic_position_2": "2. Препятствие или влияние",
    "celtic_position_3": "3. Корень проблемы",
    "celtic_position_4": "4. Прошлое",
    "celtic_position_5": "5. Ваш потенциал",
    "celtic_position_6": "6. Будущее",
    "celtic_position_7": "7. Ваше отношение к ситуации",
    "celtic_position_8": "8. Внешние влияния",
    "celtic_position_9": "9. Надежды и опасения",
    "celtic_position_10": "10. Итог",
    
    # Дополнительные тексты для кельтского креста
    "celtic_cross_header": "✝️ Кельтский крест\nГлубокий расклад, раскрывающий разные аспекты вашей ситуации:",
    "celtic_cross_note": "Внимательно изучите значения карт в каждой позиции:",
    "celtic_cross_footer": "🔮 Этот расклад даёт полную картину вашей ситуации. Обратите внимание на взаимосвязи между картами.",
    
    # Тексты для комплексного расклада
    "complex_welcome": "🧠 Комплексный расклад с аналитическими вопросами\nОпишите вашу ситуацию как можно подробнее, и я сформулирую вопросы для глубокого анализа.",
    "complex_refining": "🔍 Вот вопросы, которые я подготовила для вашего расклада:\n\n{questions}\n\nВы можете подтвердить эти вопросы или уточнить их (до 5 раз).",
    "complex_drawing": "🃏 Теперь вытяните карты для каждого вопроса. Нажмите на кнопку ниже.",
    "complex_interpretation": "🔮 Ваш комплексный расклад готов!\n\n{interpretation}",
    "complex_cancel": "❌ Расклад отменён. Вы можете начать новый расклад в любое время."
}

def add_texts():
    """Добавляет или обновляет тексты."""
    added = 0
    updated = 0
    errors = 0
    
    # Получаем существующие ключи
    existing_keys = set()
    try:
        for text in BotTextModel.scan():
            existing_keys.add(text.key)
        logger.info(f"Найдено {len(existing_keys)} существующих текстов")
    except Exception as e:
        logger.error(f"Ошибка при получении существующих текстов: {e}")
        return
    
    # Добавляем недостающие тексты
    for key, value in MISSING_TEXTS.items():
        try:
            if key in existing_keys:
                # Обновляем существующий текст
                text = BotTextModel.get(key)
                text.text = value
                text.save()
                updated += 1
                logger.info(f"Обновлен текст: {key}")
            else:
                # Добавляем новый текст
                text = BotTextModel(
                    key=key,
                    text=value,
                    description=f"Добавлено для кельтского креста ({key})"
                )
                text.save()
                added += 1
                logger.info(f"Добавлен текст: {key}")
        except Exception as e:
            errors += 1
            logger.error(f"Ошибка при обработке текста {key}: {e}")
    
    logger.info(f"Результаты: добавлено {added}, обновлено {updated}, ошибок {errors}")

if __name__ == "__main__":
    logger.info("Запуск скрипта для добавления текстов для кельтского креста")
    add_texts()
    logger.info("Работа скрипта завершена")