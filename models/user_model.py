"""
User model for DynamoDB.

This module contains the UserModel class for user data.
"""
from datetime import datetime, timezone

from models.base import (
    Model, UnicodeAttribute, NumberAttribute, UTCDateTimeAttribute, 
    BooleanAttribute, logger, REGION, DYNAMODB_HOST, TABLE_PREFIX
)


class UserModel(Model):
    """Модель для пользователей."""

    class Meta:
        table_name = f"{TABLE_PREFIX}Users"
        region = REGION
        host = DYNAMODB_HOST
        create_table = False  # Отключаем автоматическое создание таблицы

    telegram_id = NumberAttribute(hash_key=True)
    username = UnicodeAttribute(null=True)
    first_name = UnicodeAttribute(null=True)
    last_name = UnicodeAttribute(null=True)
    created_at = UTCDateTimeAttribute(default=datetime.now)
    last_reading_date = UTCDateTimeAttribute(null=True)
    display_name = UnicodeAttribute(null=True)  # Имя пользователя для обращения
    gender = UnicodeAttribute(null=True)  # Пол пользователя: "male" или "female"
    onboarding_completed = BooleanAttribute(default=False)  # Флаг завершения онбординга

    @property
    def can_read_daily(self) -> bool:
        """Проверка, может ли пользователь сделать ежедневное чтение."""
        if not self.last_reading_date:
            return True

        # Проверяем, был ли сегодня запрос
        # Обрабатываем случай, когда даты имеют разные форматы часовых поясов
        try:
            # Преобразуем обе даты в UTC для корректного сравнения
            today = datetime.now(timezone.utc).date()
            last_reading_date = self.last_reading_date.replace(tzinfo=timezone.utc).date()
            return today > last_reading_date
        except Exception as e:
            # Обработка ошибки сравнения дат с разными типами часовых поясов
            logger.error(f"Ошибка при сравнении дат: {e}")

            try:
                # Альтернативный способ проверки через разницу дней
                now = datetime.now(timezone.utc)
                time_diff = now - self.last_reading_date.replace(tzinfo=timezone.utc)

                # Если прошло больше суток, то можно получить новую карту
                return time_diff.days > 0
            except Exception as e2:
                logger.error(f"Вторая ошибка при сравнении дат: {e2}")

                # Самый простой способ: просто разрешаем получить карту
                # в случае ошибок с датами
                return True

    @classmethod
    def get_or_create(cls, telegram_id: int, **kwargs) -> 'UserModel':
        """Получить или создать пользователя."""
        try:
            return cls.get(telegram_id)
        except cls.DoesNotExist:
            user = cls(telegram_id=telegram_id, **kwargs)
            user.save()
            return user
        except Exception as e:
            logger.error(f"Ошибка при получении/создании пользователя {telegram_id}: {e}")
            return None