"""
Модуль для обработки платежей через Stripe API.
Предоставляет функции для создания платежных сессий.
"""
import os
import stripe
import logging
from typing import Dict, Any, Optional

# Настройка логгера
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация Stripe
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

# Проверка наличия API ключа
if not stripe.api_key:
    logger.error("STRIPE_SECRET_KEY не найден в переменных окружения!")

# Конфигурация продуктов
PRODUCTS = {
    'single_reading': {
        'name': 'Разовый расклад Таро',
        'description': 'Один полный расклад Таро с AI-интерпретацией',
        'price_id': None,  # Заполняется при инициализации
        'price_amount': 249,  # Рубли
        'currency': 'rub'
    },
    'monthly_subscription': {
        'name': 'Месячная подписка на расклады Таро',
        'description': 'Неограниченный доступ к раскладам Таро на один месяц',
        'price_id': None,  # Заполняется при инициализации
        'price_amount': 799,  # Рубли
        'currency': 'rub'
    },
    'premium_reading': {
        'name': 'Премиальный расклад Таро',
        'description': 'Глубокий расклад с расширенной AI-интерпретацией',
        'price_id': None,  # Заполняется при инициализации
        'price_amount': 499,  # Рубли
        'currency': 'rub'
    }
}

def create_or_get_products() -> Dict[str, Dict[str, Any]]:
    """
    Создает продукты в Stripe или получает существующие.
    
    Returns:
        Dict[str, Dict[str, Any]]: Словарь с продуктами и их идентификаторами цен
    """
    try:
        for product_key, product_data in PRODUCTS.items():
            # Проверяем существование продукта по названию
            existing_products = stripe.Product.list(
                active=True,
                limit=100
            )
            
            product_exists = False
            product_id = None
            
            for existing_product in existing_products.data:
                if existing_product.name == product_data['name']:
                    product_exists = True
                    product_id = existing_product.id
                    break
            
            # Создаем продукт если он не существует
            if not product_exists:
                product = stripe.Product.create(
                    name=product_data['name'],
                    description=product_data['description'],
                    active=True
                )
                product_id = product.id
                logger.info(f"Создан новый продукт: {product_data['name']}")
            
            # Проверяем существование цены для продукта
            existing_prices = stripe.Price.list(
                product=product_id,
                active=True,
                limit=100
            )
            
            price_exists = False
            
            for existing_price in existing_prices.data:
                if (existing_price.unit_amount == product_data['price_amount'] * 100 and 
                    existing_price.currency == product_data['currency']):
                    price_exists = True
                    PRODUCTS[product_key]['price_id'] = existing_price.id
                    break
            
            # Создаем цену если она не существует
            if not price_exists:
                price = stripe.Price.create(
                    product=product_id,
                    unit_amount=product_data['price_amount'] * 100,
                    currency=product_data['currency'],
                    active=True,
                    recurring=None if 'subscription' not in product_key else {
                        'interval': 'month',
                        'interval_count': 1
                    }
                )
                PRODUCTS[product_key]['price_id'] = price.id
                logger.info(f"Создана новая цена для продукта: {product_data['name']}")
        
        return PRODUCTS
    except Exception as e:
        logger.error(f"Ошибка при создании продуктов в Stripe: {e}")
        return PRODUCTS


def create_checkout_session(product_key: str, telegram_id: int) -> Optional[str]:
    """
    Создает сессию оплаты в Stripe.
    
    Args:
        product_key (str): Ключ продукта из словаря PRODUCTS
        telegram_id (int): Идентификатор пользователя в Telegram
        
    Returns:
        Optional[str]: URL для оплаты или None в случае ошибки
    """
    try:
        # Обновляем продукты и цены
        products = create_or_get_products()
        
        # Проверяем, что у продукта есть price_id
        if not products[product_key]['price_id']:
            logger.error(f"Для продукта {product_key} не найден price_id")
            return None
        
        # Определяем режим оплаты
        mode = 'subscription' if 'subscription' in product_key else 'payment'
        
        # Создаем сессию оплаты
        checkout_session = stripe.checkout.Session.create(
            line_items=[{
                'price': products[product_key]['price_id'],
                'quantity': 1
            }],
            client_reference_id=str(telegram_id),  # Используем для идентификации пользователя
            mode=mode,
            success_url=f'https://t.me/ValTarobot?start=payment_success_{mode}_{product_key}',
            cancel_url=f'https://t.me/ValTarobot?start=payment_canceled',
            metadata={
                'telegram_id': telegram_id,
                'product_key': product_key
            }
        )
        
        logger.info(f"Создана сессия оплаты для пользователя {telegram_id}, продукт: {product_key}")
        return checkout_session.url
    except Exception as e:
        logger.error(f"Ошибка при создании сессии оплаты: {e}")
        return None


def process_webhook_event(event_data: Dict[str, Any]) -> bool:
    """
    Обрабатывает webhook-события от Stripe.
    
    Args:
        event_data (Dict[str, Any]): Данные события
        
    Returns:
        bool: True если обработка прошла успешно, иначе False
    """
    try:
        event = stripe.Event.construct_from(event_data, stripe.api_key)
        
        # Обработка успешного платежа
        if event.type == 'checkout.session.completed':
            session = event.data.object
            telegram_id = session.metadata.get('telegram_id')
            product_key = session.metadata.get('product_key')
            
            if telegram_id and product_key:
                logger.info(f"Успешная оплата от пользователя {telegram_id} за {product_key}")
                
                # Здесь следует добавить логику активации продукта для пользователя
                # Например, обновление данных в БД о подписке или разовой покупке
                
                return True
        
        # Обработка других событий при необходимости
        
        return True
    except Exception as e:
        logger.error(f"Ошибка при обработке webhook от Stripe: {e}")
        return False


def is_product_active(telegram_id: int, product_key: str) -> bool:
    """
    Проверяет, активен ли продукт для пользователя.
    Заглушка, реальная логика должна быть реализована в соответствии с вашей БД.
    
    Args:
        telegram_id (int): Идентификатор пользователя в Telegram
        product_key (str): Ключ продукта
        
    Returns:
        bool: True если продукт активен, иначе False
    """
    # TODO: Реализовать проверку через базу данных
    return False


# Автоматическая инициализация продуктов при импорте модуля
if stripe.api_key:
    try:
        create_or_get_products()
    except Exception as e:
        logger.error(f"Ошибка при инициализации продуктов Stripe: {e}")