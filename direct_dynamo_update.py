#!/usr/bin/env python3
"""
Скрипт для прямого добавления текстов в DynamoDB с использованием boto3.
"""

import logging
import os
import boto3
from botocore.exceptions import ClientError

# Настройка логирования
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Префикс таблиц DynamoDB
TABLE_PREFIX = "TarotBot_"

def get_dynamodb_client():
    """Получение клиента DynamoDB."""
    region = os.environ.get('AWS_REGION', 'us-east-1')
    
    # Для локальной разработки используем эндпоинт localhost:8000
    endpoint_url = os.environ.get('DYNAMODB_ENDPOINT', None)
    
    return boto3.client('dynamodb', 
                       region_name=region,
                       endpoint_url=endpoint_url)

def get_dynamodb_resource():
    """Получение ресурса DynamoDB."""
    region = os.environ.get('AWS_REGION', 'us-east-1')
    
    # Для локальной разработки используем эндпоинт localhost:8000
    endpoint_url = os.environ.get('DYNAMODB_ENDPOINT', None)
    
    return boto3.resource('dynamodb', 
                         region_name=region,
                         endpoint_url=endpoint_url)

def add_complex_command_texts():
    """Добавление текстов для комплексного расклада напрямую через boto3."""
    
    # Тексты для комплексного расклада
    complex_texts = {
        "cmd_complex": {
            "text": "🧠 Комплексный расклад с аналитическими вопросами",
            "description": "Описание команды /complex"
        },
        "complex_welcome": {
            "text": "🔮 Добро пожаловать в комплексный расклад! Здесь я задам аналитические вопросы, " +
                  "основанные на вашей ситуации, и выполню расклад для каждого вопроса. " +
                  "Опишите ситуацию, которую хотите проанализировать:",
            "description": "Текст приветствия для комплексного расклада"
        },
        "complex_refining": {
            "text": "✨ Я сформулировала {num_questions} вопроса для анализа вашей ситуации. " +
                  "Вы можете скорректировать их или оставить как есть:\n\n{questions}\n\n" +
                  "Нажмите 'Продолжить' или отправьте свои уточнения.",
            "description": "Текст для уточнения вопросов в комплексном раскладе"
        },
        "complex_drawing": {
            "text": "🧙‍♀️ Отлично! Сейчас я разложу карты для каждого вопроса. " +
                  "Это займет несколько секунд...",
            "description": "Текст при выборе карт в комплексном раскладе"
        },
        "complex_interpretation": {
            "text": "💫 Вот результаты комплексного расклада:\n\n{interpretation}\n\n" +
                  "Если у вас есть вопросы по толкованию, не стесняйтесь спрашивать!",
            "description": "Текст с результатами комплексного расклада"
        },
        "complex_cancel": {
            "text": "❌ Комплексный расклад отменен. Если захотите попробовать снова, " +
                  "используйте команду /complex.",
            "description": "Текст при отмене комплексного расклада"
        }
    }
    
    # Получаем доступ к таблице
    dynamodb = get_dynamodb_resource()
    table = dynamodb.Table(f"{TABLE_PREFIX}BotTexts")
    
    # Добавляем или обновляем записи
    for key, data in complex_texts.items():
        try:
            # Проверяем, существует ли запись
            response = table.get_item(Key={'key': key})
            
            if 'Item' in response:
                # Обновляем существующую запись
                table.update_item(
                    Key={'key': key},
                    UpdateExpression="set #txt = :t, #desc = :d",
                    ExpressionAttributeNames={
                        '#txt': 'text',
                        '#desc': 'description'
                    },
                    ExpressionAttributeValues={
                        ':t': data['text'],
                        ':d': data['description']
                    }
                )
                logger.info(f"Обновлена запись с ключом '{key}'")
            else:
                # Создаем новую запись
                table.put_item(Item={
                    'key': key,
                    'text': data['text'],
                    'description': data['description']
                })
                logger.info(f"Создана новая запись с ключом '{key}'")
                
        except ClientError as e:
            logger.error(f"Ошибка при работе с записью '{key}': {e}")

if __name__ == "__main__":
    logger.info("Запуск процесса прямого добавления текстов в DynamoDB")
    add_complex_command_texts()
    logger.info("Процесс добавления текстов завершен")