"""
Скрипт для тестирования функциональности таблицы кнопок.
Проверяет наличие таблицы, создание, обновление и получение кнопок с учетом флага видимости.
"""
import logging
from dynamo_buttons import (
    populate_buttons, 
    get_button_text, 
    get_buttons_by_category, 
    get_all_buttons,
    get_visible_buttons,
    update_button,
    create_button
)
from dynamo_models import ButtonModel

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_table_exists():
    """Проверяет существование таблицы кнопок."""
    logger.info("Проверка существования таблицы кнопок...")
    exists = ButtonModel.exists()
    logger.info(f"Таблица Tarot-Buttons {'существует' if exists else 'не существует'}")
    return exists

def test_populate_buttons():
    """Проверяет заполнение таблицы кнопками по умолчанию."""
    logger.info("Заполнение таблицы кнопками по умолчанию...")
    result = populate_buttons()
    logger.info(f"Результат заполнения таблицы: {'успешно' if result else 'без изменений'}")
    return result

def test_get_buttons():
    """Проверяет получение кнопок из таблицы."""
    logger.info("Получение всех кнопок...")
    all_buttons = get_all_buttons()
    logger.info(f"Всего кнопок: {len(all_buttons)}")
    
    logger.info("Получение только видимых кнопок...")
    visible_buttons = get_visible_buttons()
    logger.info(f"Видимых кнопок: {len(visible_buttons)}")
    
    logger.info("Получение кнопок категории 'main_menu'...")
    main_menu_buttons = get_buttons_by_category("main_menu")
    logger.info(f"Кнопок в категории 'main_menu': {len(main_menu_buttons)}")
    
    logger.info("Получение только видимых кнопок категории 'main_menu'...")
    visible_main_menu_buttons = get_buttons_by_category("main_menu", only_visible=True)
    logger.info(f"Видимых кнопок в категории 'main_menu': {len(visible_main_menu_buttons)}")
    
    return {
        "total": len(all_buttons),
        "visible": len(visible_buttons),
        "main_menu": len(main_menu_buttons),
        "visible_main_menu": len(visible_main_menu_buttons)
    }

def test_update_visibility():
    """Проверяет обновление видимости кнопки."""
    test_button_id = "daily_button"
    
    # Проверяем текущее состояние
    logger.info(f"Проверка текущего состояния кнопки {test_button_id}...")
    button = ButtonModel.get(test_button_id)
    original_visibility = button.is_visible
    logger.info(f"Текущая видимость: {original_visibility}")
    
    # Инвертируем состояние
    new_visibility = not original_visibility
    logger.info(f"Изменение видимости на {new_visibility}...")
    result = update_button(test_button_id, is_visible=new_visibility)
    logger.info(f"Результат обновления: {'успешно' if result else 'ошибка'}")
    
    # Проверяем изменение
    button = ButtonModel.get(test_button_id)
    logger.info(f"Новая видимость: {button.is_visible}")
    
    # Возвращаем в исходное состояние
    logger.info(f"Возврат видимости в исходное состояние ({original_visibility})...")
    result = update_button(test_button_id, is_visible=original_visibility)
    logger.info(f"Результат возврата: {'успешно' if result else 'ошибка'}")
    
    return result

def test_create_button_with_visibility():
    """Проверяет создание новой кнопки с флагом видимости."""
    test_button_id = "test_visibility_button"
    
    # Удаляем кнопку, если она уже существует
    try:
        button = ButtonModel.get(test_button_id)
        button.delete()
        logger.info(f"Существующая кнопка {test_button_id} удалена")
    except ButtonModel.DoesNotExist:
        pass
    
    # Создаем кнопку с видимостью = False
    logger.info(f"Создание кнопки {test_button_id} с видимостью = False...")
    result = create_button(
        button_id=test_button_id,
        text="Тестовая кнопка с видимостью",
        callback_data="test_visibility",
        category="test",
        description="Кнопка для тестирования флага видимости",
        is_visible=False
    )
    logger.info(f"Результат создания: {'успешно' if result else 'ошибка'}")
    
    # Проверяем, что кнопка создана с нужной видимостью
    try:
        button = ButtonModel.get(test_button_id)
        logger.info(f"Видимость созданной кнопки: {button.is_visible}")
        
        # Удаляем тестовую кнопку
        button.delete()
        logger.info(f"Тестовая кнопка {test_button_id} удалена")
        return not button.is_visible
    except ButtonModel.DoesNotExist:
        logger.error(f"Кнопка {test_button_id} не была создана")
        return False
    except Exception as e:
        logger.error(f"Ошибка при проверке созданной кнопки: {e}")
        return False

def run_all_tests():
    """Запуск всех тестов."""
    logger.info("=== Запуск тестов таблицы кнопок ===")
    
    # Проверка существования таблицы
    if not test_table_exists():
        logger.info("Таблица не существует, создаем...")
        test_populate_buttons()
    
    # Тестирование получения кнопок
    test_get_buttons()
    
    # Тестирование обновления видимости
    test_update_visibility()
    
    # Тестирование создания кнопки с флагом видимости
    test_create_button_with_visibility()
    
    logger.info("=== Тесты завершены ===")

if __name__ == "__main__":
    run_all_tests()