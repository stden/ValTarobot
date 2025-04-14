#!/usr/bin/env python3
"""
Скрипт для добавления полного набора Старших Арканов.
"""
import logging
from datetime import datetime
from pynamodb.exceptions import DoesNotExist

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Импортируем модели
from dynamo_models import CardModel

def add_major_arcana():
    """
    Добавляет полный набор из 22 карт Старших Арканов.
    """
    logger.info("Добавление Старших Арканов")
    
    # Старшие арканы (дополняем ранее добавленные)
    major_arcana = [
        # В связи с тем, что первые 3 карты уже добавлены, начнем с 4-й
        {
            "id": 4,
            "name": "Императрица",
            "description": "Карта изобилия, творческой энергии и заботы.",
            "upright_meaning": "Изобилие, плодородие, материнство, творчество, гармония с природой.",
            "reversed_meaning": "Блокировка творчества, зависимость, чрезмерная забота, пренебрежение собой.",
            "image_url": "https://example.com/tarot/cards/4.jpg"
        },
        {
            "id": 5,
            "name": "Император",
            "description": "Карта власти, лидерства и стабильности.",
            "upright_meaning": "Власть, авторитет, структура, контроль, защита, стабильность, отцовская фигура.",
            "reversed_meaning": "Доминирование, чрезмерный контроль, негибкость, потеря контроля, незрелость.",
            "image_url": "https://example.com/tarot/cards/5.jpg"
        },
        {
            "id": 6,
            "name": "Иерофант",
            "description": "Карта духовного наставничества и традиций.",
            "upright_meaning": "Духовное наставничество, традиции, обучение, вера, конформизм, моральные ценности.",
            "reversed_meaning": "Догматизм, чрезмерное следование правилам, бунт, неортодоксальные подходы.",
            "image_url": "https://example.com/tarot/cards/6.jpg"
        },
        {
            "id": 7,
            "name": "Влюбленные",
            "description": "Карта любви, выбора и гармонии.",
            "upright_meaning": "Любовь, гармония, отношения, ценности, выбор, союз, эмоциональная связь.",
            "reversed_meaning": "Дисгармония, дисбаланс, неверный выбор, разрыв, внутренний конфликт.",
            "image_url": "https://example.com/tarot/cards/7.jpg"
        },
        {
            "id": 8,
            "name": "Колесница",
            "description": "Карта победы, контроля и целеустремленности.",
            "upright_meaning": "Победа, решительность, сила воли, контроль, успех, прогресс, преодоление препятствий.",
            "reversed_meaning": "Отсутствие контроля, агрессия, поражение, потеря направления, препятствия.",
            "image_url": "https://example.com/tarot/cards/8.jpg"
        },
        {
            "id": 9,
            "name": "Сила",
            "description": "Карта внутренней силы, мужества и сострадания.",
            "upright_meaning": "Внутренняя сила, храбрость, убеждение, сострадание, контроль, терпение.",
            "reversed_meaning": "Слабость, неуверенность, сомнение, жестокость, потеря самообладания.",
            "image_url": "https://example.com/tarot/cards/9.jpg"
        },
        {
            "id": 10,
            "name": "Отшельник",
            "description": "Карта самоанализа, внутреннего поиска и мудрости.",
            "upright_meaning": "Самоанализ, поиск истины, внутреннее руководство, одиночество, размышление.",
            "reversed_meaning": "Изоляция, одиночество, избегание, потеря пути, незрелость, регресс.",
            "image_url": "https://example.com/tarot/cards/10.jpg"
        },
        {
            "id": 11,
            "name": "Колесо Фортуны",
            "description": "Карта судьбы, перемен и новых возможностей.",
            "upright_meaning": "Судьба, удача, перемены, циклы, поворотные моменты, движение вперёд.",
            "reversed_meaning": "Неудача, внешний контроль, плохой выбор времени, нарушение прогресса.",
            "image_url": "https://example.com/tarot/cards/11.jpg"
        },
        {
            "id": 12,
            "name": "Справедливость",
            "description": "Карта правосудия, равновесия и честности.",
            "upright_meaning": "Справедливость, истина, ясность, причина и следствие, правосудие, честность.",
            "reversed_meaning": "Несправедливость, дисбаланс, нечестность, отсутствие ответственности.",
            "image_url": "https://example.com/tarot/cards/12.jpg"
        },
        {
            "id": 13,
            "name": "Повешенный",
            "description": "Карта жертвенности, нового видения и паузы.",
            "upright_meaning": "Жертва, приостановка, новая перспектива, сдача, промедление, смирение.",
            "reversed_meaning": "Сопротивление, бесполезные жертвы, застой, нерешительность.",
            "image_url": "https://example.com/tarot/cards/13.jpg"
        },
        {
            "id": 14,
            "name": "Смерть",
            "description": "Карта трансформации, окончания и нового начала.",
            "upright_meaning": "Трансформация, окончание, изменение, переход, освобождение от прошлого.",
            "reversed_meaning": "Сопротивление изменениям, застой, неспособность двигаться дальше.",
            "image_url": "https://example.com/tarot/cards/14.jpg"
        },
        {
            "id": 15,
            "name": "Умеренность",
            "description": "Карта гармонии, баланса и терпения.",
            "upright_meaning": "Баланс, умеренность, терпение, адаптация, сотрудничество, гармония.",
            "reversed_meaning": "Дисбаланс, избыток, недостаток сотрудничества, конфликт интересов.",
            "image_url": "https://example.com/tarot/cards/15.jpg"
        },
        {
            "id": 16,
            "name": "Дьявол",
            "description": "Карта искушения, привязанности и материализма.",
            "upright_meaning": "Привязанность, зависимость, материализм, сексуальность, теневая сторона.",
            "reversed_meaning": "Освобождение, откровение, отсоединение, восстановление власти.",
            "image_url": "https://example.com/tarot/cards/16.jpg"
        },
        {
            "id": 17,
            "name": "Башня",
            "description": "Карта внезапных изменений, откровений и освобождения.",
            "upright_meaning": "Разрушение, хаос, внезапные изменения, откровение, пробуждение, правда.",
            "reversed_meaning": "Избегание катастрофы, боязнь перемен, задержка неизбежного краха.",
            "image_url": "https://example.com/tarot/cards/17.jpg"
        },
        {
            "id": 18,
            "name": "Звезда",
            "description": "Карта надежды, вдохновения и душевного спокойствия.",
            "upright_meaning": "Надежда, вера, духовность, вдохновение, щедрость, исцеление.",
            "reversed_meaning": "Отчаяние, неверие, пессимизм, отсутствие вдохновения, нежелание помогать.",
            "image_url": "https://example.com/tarot/cards/18.jpg"
        },
        {
            "id": 19,
            "name": "Луна",
            "description": "Карта иллюзий, интуиции и подсознания.",
            "upright_meaning": "Иллюзия, интуиция, неопределенность, подсознание, сны, тайны, страхи.",
            "reversed_meaning": "Замешательство, страх, непонимание, обман, тревога, заблуждение.",
            "image_url": "https://example.com/tarot/cards/19.jpg"
        },
        {
            "id": 20,
            "name": "Солнце",
            "description": "Карта радости, успеха и жизненной энергии.",
            "upright_meaning": "Радость, успех, праздник, позитивность, энтузиазм, жизненные силы.",
            "reversed_meaning": "Временная радость, ложный позитив, чрезмерный оптимизм, неудовлетворение.",
            "image_url": "https://example.com/tarot/cards/20.jpg"
        },
        {
            "id": 21,
            "name": "Суд",
            "description": "Карта возрождения, самоанализа и обновления.",
            "upright_meaning": "Возрождение, обновление, пробуждение, суд, прощение, преображение.",
            "reversed_meaning": "Самокритика, сомнение, пропущенные возможности, неспособность учиться.",
            "image_url": "https://example.com/tarot/cards/21.jpg"
        },
        {
            "id": 22,
            "name": "Мир",
            "description": "Карта завершения, целостности и достижения.",
            "upright_meaning": "Завершение, достижение, интеграция, гармония, путешествие, целостность.",
            "reversed_meaning": "Незавершенность, отсутствие закрытия, препятствия, отсутствие видения.",
            "image_url": "https://example.com/tarot/cards/22.jpg"
        }
    ]
    
    # Добавляем карты
    count = 0
    for card_data in major_arcana:
        try:
            # Проверяем, существует ли уже карта с таким ID
            try:
                existing_card = CardModel.get(card_data["id"])
                logger.info(f"Карта {card_data['name']} (ID: {card_data['id']}) уже существует, пропускаем")
                continue
            except DoesNotExist:
                pass  # Карты нет, можно добавлять
            
            # Создаем и сохраняем карту
            card = CardModel(
                id=card_data["id"],
                name=card_data["name"],
                description=card_data["description"],
                upright_meaning=card_data["upright_meaning"],
                reversed_meaning=card_data["reversed_meaning"],
                image_url=card_data["image_url"],
                created_at=datetime.now()
            )
            card.save()
            count += 1
            logger.info(f"Добавлена карта: {card_data['name']} (ID: {card_data['id']})")
        except Exception as e:
            logger.error(f"Ошибка при добавлении карты {card_data['name']}: {e}")
    
    logger.info(f"Добавлено {count} карт Старших Арканов")
    return count

if __name__ == "__main__":
    add_major_arcana()