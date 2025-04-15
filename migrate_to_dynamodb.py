"""
Скрипт для миграции данных из PostgreSQL в DynamoDB.
"""
import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import boto3
from pynamodb.connection import Connection

from models import Base, Card, User, Reading, ReadingCard, DailyReading, BotText
from dynamo_models import (
    CardModel, UserModel, ReadingModel, BotTextModel, 
    CardMap, create_tables, init_dynamodb
)

# Настройки подключения к PostgreSQL
DATABASE_URL = os.environ.get("DATABASE_URL")

# Настройки подключения к DynamoDB
REGION = os.environ.get('AWS_REGION', 'eu-north-1')  # Северная Европа (Стокгольм)
DYNAMODB_HOST = os.environ.get('DYNAMODB_HOST')

def setup_postgres_connection():
    """Настройка подключения к PostgreSQL."""
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()
    return session

def check_dynamodb_connection():
    """Проверка подключения к DynamoDB."""
    try:
        # Используем boto3 для проверки соединения
        dynamodb = boto3.resource('dynamodb', region_name=REGION, endpoint_url=DYNAMODB_HOST)
        tables = list(dynamodb.tables.all())
        print(f"Успешное подключение к DynamoDB. Найдено таблиц: {len(tables)}")
        return True
    except Exception as e:
        print(f"Ошибка подключения к DynamoDB: {e}")
        return False

def migrate_cards(session):
    """Миграция карт Таро из PostgreSQL в DynamoDB."""
    print("Начинаю миграцию карт...")
    
    # Получаем все карты из PostgreSQL
    cards = session.query(Card).all()
    
    # Создаем таблицу, если она не существует
    if not CardModel.exists():
        CardModel.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
        print("Создана таблица для карт в DynamoDB")
    
    # Мигрируем данные
    count = 0
    for card in cards:
        try:
            # Проверяем, существует ли карта
            try:
                existing_card = CardModel.get(card.id)
                # Если существует, обновляем
                existing_card.name = card.name
                existing_card.description = card.description
                existing_card.upright_meaning = card.upright_meaning
                existing_card.reversed_meaning = card.reversed_meaning
                existing_card.image_url = card.image_url
                existing_card.save()
            except CardModel.DoesNotExist:
                # Если не существует, создаем
                CardModel(
                    id=card.id,
                    name=card.name,
                    description=card.description,
                    upright_meaning=card.upright_meaning,
                    reversed_meaning=card.reversed_meaning,
                    image_url=card.image_url
                ).save()
            count += 1
        except Exception as e:
            print(f"Ошибка при миграции карты {card.id}: {e}")
    
    print(f"Миграция карт завершена. Перенесено {count} карт из {len(cards)}.")

def migrate_users(session):
    """Миграция пользователей из PostgreSQL в DynamoDB."""
    print("Начинаю миграцию пользователей...")
    
    # Получаем всех пользователей из PostgreSQL
    users = session.query(User).all()
    
    # Создаем таблицу, если она не существует
    if not UserModel.exists():
        UserModel.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
        print("Создана таблица для пользователей в DynamoDB")
    
    # Мигрируем данные
    count = 0
    for user in users:
        try:
            # Получаем информацию о последнем ежедневном чтении
            daily_reading = session.query(DailyReading).filter_by(user_id=user.id).first()
            last_reading_date = daily_reading.last_reading if daily_reading else None
            
            # Проверяем, существует ли пользователь
            try:
                existing_user = UserModel.get(user.telegram_id)
                # Если существует, обновляем
                existing_user.username = user.username
                existing_user.first_name = user.first_name
                existing_user.last_name = user.last_name
                existing_user.created_at = user.created_at
                existing_user.last_reading_date = last_reading_date
                existing_user.save()
            except UserModel.DoesNotExist:
                # Если не существует, создаем
                UserModel(
                    telegram_id=user.telegram_id,
                    username=user.username,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    created_at=user.created_at,
                    last_reading_date=last_reading_date
                ).save()
            count += 1
        except Exception as e:
            print(f"Ошибка при миграции пользователя {user.id}: {e}")
    
    print(f"Миграция пользователей завершена. Перенесено {count} пользователей из {len(users)}.")

def migrate_readings(session):
    """Миграция чтений из PostgreSQL в DynamoDB."""
    print("Начинаю миграцию чтений...")
    
    # Получаем все чтения из PostgreSQL
    readings = session.query(Reading).all()
    
    # Создаем таблицу, если она не существует
    if not ReadingModel.exists():
        ReadingModel.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
        print("Создана таблица для чтений в DynamoDB")
    
    # Мигрируем данные
    count = 0
    for reading in readings:
        try:
            # Получаем пользователя
            user = session.query(User).filter_by(id=reading.user_id).first()
            if not user:
                print(f"Пропускаю чтение {reading.id}: пользователь не найден")
                continue
            
            # Получаем карты из чтения
            reading_cards = session.query(ReadingCard).filter_by(reading_id=reading.id).all()
            cards_list = []
            
            for rc in reading_cards:
                card = session.query(Card).filter_by(id=rc.card_id).first()
                if card:
                    cards_list.append(
                        CardMap(
                            card_id=card.id,
                            name=card.name,
                            position=rc.position,
                            is_reversed=rc.is_reversed
                        )
                    )
            
            # Проверяем, существует ли чтение
            try:
                existing_reading = ReadingModel.get(str(reading.id))
                # Если существует, обновляем
                existing_reading.telegram_id = user.telegram_id
                existing_reading.layout_type = reading.layout_type
                existing_reading.timestamp = reading.timestamp
                existing_reading.question = reading.question
                existing_reading.cards = cards_list
                existing_reading.save()
            except ReadingModel.DoesNotExist:
                # Если не существует, создаем
                ReadingModel(
                    id=str(reading.id),
                    telegram_id=user.telegram_id,
                    layout_type=reading.layout_type,
                    timestamp=reading.timestamp,
                    question=reading.question,
                    cards=cards_list
                ).save()
            count += 1
        except Exception as e:
            print(f"Ошибка при миграции чтения {reading.id}: {e}")
    
    print(f"Миграция чтений завершена. Перенесено {count} чтений из {len(readings)}.")

def migrate_bot_texts(session):
    """Миграция текстов бота из PostgreSQL в DynamoDB."""
    print("Начинаю миграцию текстов бота...")
    
    # Получаем все тексты из PostgreSQL
    texts = session.query(BotText).all()
    
    # Создаем таблицу, если она не существует
    if not BotTextModel.exists():
        BotTextModel.create_table(read_capacity_units=5, write_capacity_units=5, wait=True)
        print("Создана таблица для текстов бота в DynamoDB")
    
    # Мигрируем данные
    count = 0
    for text in texts:
        try:
            # Проверяем, существует ли текст
            try:
                existing_text = BotTextModel.get(text.key)
                # Если существует, обновляем
                existing_text.text = text.text
                existing_text.description = text.description
                existing_text.save()
            except BotTextModel.DoesNotExist:
                # Если не существует, создаем
                BotTextModel(
                    key=text.key,
                    text=text.text,
                    description=text.description
                ).save()
            count += 1
        except Exception as e:
            print(f"Ошибка при миграции текста {text.id}: {e}")
    
    print(f"Миграция текстов бота завершена. Перенесено {count} текстов из {len(texts)}.")

def run_migration():
    """Запуск полной миграции данных."""
    print("Начинаю процесс миграции из PostgreSQL в DynamoDB...")
    
    # Проверяем соединение с DynamoDB
    if not check_dynamodb_connection():
        print("Миграция прервана из-за проблем с подключением к DynamoDB.")
        return False
    
    # Настраиваем соединение с PostgreSQL
    try:
        session = setup_postgres_connection()
        print("Успешное подключение к PostgreSQL.")
    except Exception as e:
        print(f"Ошибка подключения к PostgreSQL: {e}")
        return False
    
    try:
        # Запускаем миграцию данных
        migrate_cards(session)
        migrate_users(session)
        migrate_readings(session)
        migrate_bot_texts(session)
        
        # Проверка количества перенесенных данных
        cards_count = CardModel.count()
        users_count = UserModel.count()
        readings_count = ReadingModel.count()
        texts_count = BotTextModel.count()
        
        print("\nИтоги миграции:")
        print(f"- Карт в DynamoDB: {cards_count}")
        print(f"- Пользователей в DynamoDB: {users_count}")
        print(f"- Чтений в DynamoDB: {readings_count}")
        print(f"- Текстов бота в DynamoDB: {texts_count}")
        
        print("\nМиграция успешно завершена!")
        return True
    except Exception as e:
        print(f"Ошибка во время миграции: {e}")
        return False
    finally:
        session.close()

if __name__ == "__main__":
    # Запуск миграции
    run_migration()