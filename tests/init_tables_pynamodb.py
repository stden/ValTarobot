"""
Mock для init_tables_pynamodb.py, используемый для тестирования.
Имитирует создание таблиц с использованием PynamoDB.
"""

def create_tables():
    """
    Мок-функция для создания таблиц DynamoDB с использованием PynamoDB.
    
    Returns:
        list: Список созданных таблиц
    """
    return [
        "Tarot-TarotCards",
        "Tarot-Users",
        "Tarot-Readings",
        "Tarot-BotTexts",
        "Tarot-Buttons",
        "Tarot-Payments",
        "Tarot-OpenAIPrompts",
        "Tarot-UserMessages"
    ]

def load_initial_data():
    """
    Мок-функция для загрузки начальных данных в таблицы DynamoDB.
    
    Returns:
        dict: Статистика загруженных данных
    """
    return {
        "cards_count": 78,
        "texts_count": 20,
        "buttons_count": 15
    }

def main():
    """
    Мок-функция основной точки входа в скрипт.
    """
    create_tables()
    load_initial_data()

if __name__ == "__main__":
    main()
