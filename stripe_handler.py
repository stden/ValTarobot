"""
Модуль для работы с платежной системой Stripe.
Позволяет создавать платежные сессии и проверять статус платежей.
"""
import os
import logging
import stripe
from datetime import datetime
from typing import Dict, Any, Optional, Tuple

from dynamo_models import PaymentModel, UserModel

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация Stripe API
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', '')

# Получаем доменное имя для редиректов
REPLIT_DEV_DOMAIN = os.environ.get('REPLIT_DEV_DOMAIN', '')
REPLIT_DOMAINS = os.environ.get('REPLIT_DOMAINS', '').split(',')[0] if os.environ.get('REPLIT_DOMAINS') else ''
DOMAIN = REPLIT_DEV_DOMAIN if os.environ.get('REPLIT_DEPLOYMENT') else REPLIT_DOMAINS

# Настройки платежей
PAYMENT_TYPES = {
    'single_reading': {
        'name': 'Один расклад Таро',
        'description': 'Доступ к одному индивидуальному раскладу Таро с подробным анализом',
        'amount': 399,  # в рублях
        'currency': 'rub',
        'image': 'https://tarotai.repl.co/static/img/single_reading.jpg',
        'interval': None
    },
    'premium_reading': {
        'name': 'Премиум-расклад Таро',
        'description': 'Расширенный расклад Таро с глубоким анализом и дополнительными картами',
        'amount': 699,  # в рублях
        'currency': 'rub',
        'image': 'https://tarotai.repl.co/static/img/premium_reading.jpg',
        'interval': None
    },
    'monthly_subscription': {
        'name': 'Ежемесячная подписка',
        'description': 'Неограниченный доступ ко всем раскладам Таро на 30 дней',
        'amount': 1299,  # в рублях
        'currency': 'rub',
        'image': 'https://tarotai.repl.co/static/img/subscription.jpg',
        'interval': 'month'
    }
}

def create_checkout_session(telegram_id: int, payment_type: str, quantity: int = 1) -> Tuple[bool, str, Optional[str]]:
    """
    Создает сессию оплаты в Stripe.
    
    Args:
        telegram_id: ID пользователя в Telegram
        payment_type: Тип платежа ('single_reading', 'premium_reading', 'monthly_subscription')
        quantity: Количество единиц товара
        
    Returns:
        Tuple[bool, str, Optional[str]]: (успех, сообщение, URL платежной сессии)
    """
    try:
        # Проверяем, что платежный тип существует
        if payment_type not in PAYMENT_TYPES:
            return False, f"Неизвестный тип платежа: {payment_type}", None
        
        # Получаем настройки платежа
        payment_config = PAYMENT_TYPES[payment_type]
        
        # Получаем или создаем пользователя
        user = UserModel.get_or_create(telegram_id)
        if not user:
            return False, "Не удалось получить данные пользователя", None
            
        # Создаем метаданные платежа
        metadata = {
            'telegram_id': str(telegram_id),
            'payment_type': payment_type,
            'username': user.username or 'Unknown',
            'display_name': user.display_name or user.first_name or 'Пользователь'
        }
        
        # Определяем URL для редиректов
        success_url = f"https://{DOMAIN}/payment/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"https://{DOMAIN}/payment/cancel?session_id={{CHECKOUT_SESSION_ID}}"
        
        # Создаем платеж в Stripe
        if payment_config['interval']:
            # Для подписки
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': payment_config['currency'],
                        'product_data': {
                            'name': payment_config['name'],
                            'description': payment_config['description'],
                            'images': [payment_config['image']] if payment_config.get('image') else []
                        },
                        'unit_amount': int(payment_config['amount'] * 100),  # в копейках
                        'recurring': {
                            'interval': payment_config['interval'],
                            'interval_count': 1
                        }
                    },
                    'quantity': quantity
                }],
                mode='subscription',
                success_url=success_url,
                cancel_url=cancel_url,
                client_reference_id=str(telegram_id),
                metadata=metadata,
                locale='ru'
            )
        else:
            # Для разового платежа
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': payment_config['currency'],
                        'product_data': {
                            'name': payment_config['name'],
                            'description': payment_config['description'],
                            'images': [payment_config['image']] if payment_config.get('image') else []
                        },
                        'unit_amount': int(payment_config['amount'] * 100)  # в копейках
                    },
                    'quantity': quantity
                }],
                mode='payment',
                success_url=success_url,
                cancel_url=cancel_url,
                client_reference_id=str(telegram_id),
                metadata=metadata,
                locale='ru'
            )
            
        # Создаем запись о платеже в DynamoDB
        payment = PaymentModel.create_payment(
            telegram_id=telegram_id,
            payment_type=payment_type,
            amount=payment_config['amount'] * quantity,
            currency=payment_config['currency'],
            stripe_session_id=checkout_session.id,
            is_subscription=True if payment_config['interval'] else False,
            metadata=metadata
        )
        
        if not payment:
            logger.error(f"Не удалось создать запись о платеже в DynamoDB для пользователя {telegram_id}")
            
        return True, "Платежная сессия успешно создана", checkout_session.url
            
    except stripe.error.StripeError as e:
        # Обработка ошибок Stripe
        logger.error(f"Ошибка Stripe при создании сессии оплаты: {e}")
        return False, f"Ошибка платежной системы: {str(e)}", None
    except Exception as e:
        logger.error(f"Ошибка при создании сессии оплаты: {e}")
        return False, f"Произошла ошибка: {str(e)}", None

def handle_webhook_event(payload: Dict[str, Any], sig_header: str) -> bool:
    """
    Обрабатывает вебхук-события от Stripe.
    
    Args:
        payload: Данные события
        sig_header: Заголовок подписи для верификации
        
    Returns:
        bool: True если обработка успешна, иначе False
    """
    try:
        webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET', '')
        
        # Верифицируем событие
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Ошибка верификации подписи Stripe: {e}")
            return False
            
        # Обрабатываем различные типы событий
        if event['type'] == 'checkout.session.completed':
            # Платежная сессия завершена успешно
            session = event['data']['object']
            
            # Извлекаем данные из сессии
            stripe_session_id = session.get('id')
            telegram_id = int(session.get('client_reference_id', 0))
            metadata = session.get('metadata', {})
            payment_type = metadata.get('payment_type')
            
            if not stripe_session_id or not telegram_id:
                logger.error("Не удалось получить необходимые данные из события Stripe")
                return False
                
            # Обновляем статус платежа в DynamoDB
            success = update_payment_status(
                stripe_session_id=stripe_session_id,
                telegram_id=telegram_id,
                status='completed'
            )
            
            if not success:
                logger.error(f"Не удалось обновить статус платежа {stripe_session_id}")
                
            return success
            
        elif event['type'] == 'invoice.payment_succeeded':
            # Успешная оплата подписки
            invoice = event['data']['object']
            
            # Получаем данные подписки
            subscription_id = invoice.get('subscription')
            customer_id = invoice.get('customer')
            
            # Получаем метаданные подписки для идентификации пользователя
            if subscription_id:
                try:
                    subscription = stripe.Subscription.retrieve(subscription_id)
                    client_reference_id = subscription.get('client_reference_id')
                    
                    if client_reference_id:
                        telegram_id = int(client_reference_id)
                        
                        # Обновляем статус подписки пользователя
                        # TODO: Реализовать обновление статуса подписки
                        logger.info(f"Успешная оплата подписки для пользователя {telegram_id}")
                        return True
                        
                except Exception as e:
                    logger.error(f"Ошибка при обработке оплаты подписки: {e}")
            
            logger.warning("Не удалось идентифицировать пользователя для события invoice.payment_succeeded")
            return False
            
        # Другие события...
        
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при обработке вебхук-события Stripe: {e}")
        return False

def update_payment_status(stripe_session_id: str, telegram_id: int, status: str) -> bool:
    """
    Обновляет статус платежа в базе данных.
    
    Args:
        stripe_session_id: ID сессии Stripe
        telegram_id: ID пользователя в Telegram
        status: Новый статус платежа
        
    Returns:
        bool: True если обновление успешно, иначе False
    """
    try:
        # Ищем платеж по ID сессии и telegram_id пользователя
        payments = []
        for payment in PaymentModel.scan(
            filter_condition=(
                (PaymentModel.stripe_session_id == stripe_session_id) &
                (PaymentModel.telegram_id == telegram_id)
            ),
            limit=1
        ):
            payments.append(payment)
            
        if not payments:
            logger.error(f"Платеж с ID сессии {stripe_session_id} для пользователя {telegram_id} не найден")
            return False
            
        payment = payments[0]
        
        # Обновляем статус
        payment.status = status
        
        # Если платеж завершен, устанавливаем время завершения
        if status == 'completed':
            payment.completed_at = datetime.now()
            
        payment.save()
        logger.info(f"Статус платежа {payment.payment_id} обновлен на {status}")
        
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при обновлении статуса платежа: {e}")
        return False

def get_payment_link(telegram_id: int, payment_type: str) -> str:
    """
    Создает платежную ссылку для пользователя.
    
    Args:
        telegram_id: ID пользователя в Telegram
        payment_type: Тип платежа
        
    Returns:
        str: Платежная ссылка или сообщение об ошибке
    """
    success, message, url = create_checkout_session(telegram_id, payment_type)
    
    if success and url:
        return f"💳 [Оплатить онлайн]({url})"
    else:
        return f"❌ Ошибка создания платежа: {message}"

def check_user_subscription(telegram_id: int) -> bool:
    """
    Проверяет наличие активной подписки у пользователя.
    
    Args:
        telegram_id: ID пользователя в Telegram
        
    Returns:
        bool: True если есть активная подписка, иначе False
    """
    return PaymentModel.check_subscription(telegram_id)