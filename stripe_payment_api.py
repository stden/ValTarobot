"""
API для интеграции с платежной системой Stripe.
Используется для обработки платежей за расширенные толкования карт Таро
и другие платные функции.
"""
import os
import json
import logging
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
import stripe
from fastapi import APIRouter, Request, Depends, HTTPException, Header, status, Body
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация Stripe
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY")
if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY
else:
    logger.warning("STRIPE_SECRET_KEY не найден в переменных окружения")

# Определение эндпоинта для вебхуков Stripe
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET")

# Создаем роутер
router = APIRouter(prefix="/api/payments", tags=["Payments"])

# Модели данных
class CreateCheckoutSessionRequest(BaseModel):
    """Модель для создания сессии оплаты."""
    product_id: str = Field(..., description="Идентификатор продукта")
    user_id: int = Field(..., description="Telegram ID пользователя")
    quantity: int = Field(1, description="Количество единиц товара")
    price_id: Optional[str] = Field(None, description="Идентификатор цены в Stripe (если есть)")
    metadata: Optional[Dict[str, str]] = Field(None, description="Дополнительные метаданные")

class CreatePaymentLinkRequest(BaseModel):
    """Модель для создания платежной ссылки."""
    product_id: str = Field(..., description="Идентификатор продукта")
    user_id: int = Field(..., description="Telegram ID пользователя")
    price_id: Optional[str] = Field(None, description="Идентификатор цены в Stripe (если есть)")
    amount: Optional[int] = Field(None, description="Сумма в копейках/центах")
    currency: str = Field("rub", description="Валюта (по умолчанию: рубли)")
    metadata: Optional[Dict[str, str]] = Field(None, description="Дополнительные метаданные")

class PaymentStatusResponse(BaseModel):
    """Модель для ответа о статусе платежа."""
    status: str = Field(..., description="Статус платежа")
    payment_id: str = Field(..., description="Идентификатор платежа")
    amount: Optional[int] = Field(None, description="Сумма в копейках/центах")
    currency: Optional[str] = Field(None, description="Валюта")
    created_at: Optional[datetime] = Field(None, description="Дата создания")
    metadata: Optional[Dict[str, str]] = Field(None, description="Дополнительные метаданные")

# Хранилище продуктов и их цен (в реальном проекте это должно быть в БД)
PRODUCTS = {
    "daily_enhanced": {
        "name": "Расширенное толкование карты дня",
        "description": "Подробное толкование карты дня с рекомендациями",
        "price_id": "price_daily_enhanced",  # В реальном проекте заменить на ID из Stripe
        "price_amount": 19900,  # 199 рублей в копейках
        "currency": "rub"
    },
    "complex_reading": {
        "name": "Комплексный расклад",
        "description": "Профессиональный расклад с подробным анализом ситуации",
        "price_id": "price_complex_reading",  # В реальном проекте заменить на ID из Stripe
        "price_amount": 49900,  # 499 рублей в копейках
        "currency": "rub"
    },
    "personal_reading": {
        "name": "Персональный расклад",
        "description": "Индивидуальный расклад с учетом всех особенностей ситуации",
        "price_id": "price_personal_reading",  # В реальном проекте заменить на ID из Stripe
        "price_amount": 99900,  # 999 рублей в копейках
        "currency": "rub"
    }
}

# Эндпоинты API
@router.post("/create-checkout-session", response_model=Dict[str, str])
async def create_checkout_session(request: CreateCheckoutSessionRequest):
    """
    Создает новую Stripe Checkout сессию для оплаты.
    
    Args:
        request: Параметры для создания сессии
        
    Returns:
        Dict[str, str]: URL сессии и ID сессии
    """
    try:
        if not STRIPE_SECRET_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Stripe API не настроен"
            )
        
        # Получаем информацию о продукте
        product_info = PRODUCTS.get(request.product_id)
        if not product_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Продукт с ID {request.product_id} не найден"
            )
        
        # Формируем метаданные
        metadata = {
            "user_id": str(request.user_id),
            "product_id": request.product_id,
        }
        
        if request.metadata:
            metadata.update(request.metadata)
        
        # Определяем домен для редиректа
        domain_url = os.environ.get("DOMAIN_URL", "https://t.me/ValTaroDev_bot")
        
        # Создаем сессию Checkout
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": product_info["currency"],
                        "product_data": {
                            "name": product_info["name"],
                            "description": product_info["description"],
                        },
                        "unit_amount": product_info["price_amount"],
                    },
                    "quantity": request.quantity,
                }
            ],
            mode="payment",
            success_url=f"{domain_url}?success=true&session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{domain_url}?canceled=true",
            metadata=metadata,
        )
        
        # Возвращаем URL Checkout сессии
        return {
            "checkout_url": checkout_session.url,
            "session_id": checkout_session.id,
        }
    
    except stripe.error.StripeError as e:
        logger.error(f"Ошибка Stripe при создании сессии: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка Stripe: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Ошибка при создании сессии: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.post("/create-payment-link", response_model=Dict[str, str])
async def create_payment_link(request: CreatePaymentLinkRequest):
    """
    Создает платежную ссылку для оплаты через Stripe.
    
    Args:
        request: Параметры для создания платежной ссылки
        
    Returns:
        Dict[str, str]: URL платежной ссылки и её ID
    """
    try:
        if not STRIPE_SECRET_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Stripe API не настроен"
            )
        
        # Получаем информацию о продукте
        product_info = PRODUCTS.get(request.product_id)
        if not product_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Продукт с ID {request.product_id} не найден"
            )
        
        # Формируем метаданные
        metadata = {
            "user_id": str(request.user_id),
            "product_id": request.product_id,
        }
        
        if request.metadata:
            metadata.update(request.metadata)
        
        # Создаем цену, если нужно
        price_id = request.price_id
        amount = request.amount or product_info["price_amount"]
        currency = request.currency or product_info["currency"]
        
        if not price_id:
            # Создаем одноразовую цену
            price = stripe.Price.create(
                unit_amount=amount,
                currency=currency,
                product_data={
                    "name": product_info["name"],
                },
                metadata=metadata,
            )
            price_id = price.id
        
        # Создаем платежную ссылку
        payment_link = stripe.PaymentLink.create(
            line_items=[
                {
                    "price": price_id,
                    "quantity": 1,
                }
            ],
            metadata=metadata,
        )
        
        # Возвращаем URL платежной ссылки
        return {
            "payment_url": payment_link.url,
            "payment_link_id": payment_link.id,
        }
    
    except stripe.error.StripeError as e:
        logger.error(f"Ошибка Stripe при создании платежной ссылки: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка Stripe: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Ошибка при создании платежной ссылки: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.get("/payment-status/{payment_id}", response_model=PaymentStatusResponse)
async def get_payment_status(payment_id: str):
    """
    Получает статус платежа по его ID.
    
    Args:
        payment_id: ID платежа
        
    Returns:
        PaymentStatusResponse: Информация о статусе платежа
    """
    try:
        if not STRIPE_SECRET_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Stripe API не настроен"
            )
        
        # Получаем информацию о платеже
        payment_intent = stripe.PaymentIntent.retrieve(payment_id)
        
        # Формируем ответ
        return PaymentStatusResponse(
            status=payment_intent.status,
            payment_id=payment_intent.id,
            amount=payment_intent.amount,
            currency=payment_intent.currency,
            created_at=datetime.fromtimestamp(payment_intent.created),
            metadata=payment_intent.metadata,
        )
    
    except stripe.error.StripeError as e:
        logger.error(f"Ошибка Stripe при получении статуса платежа: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка Stripe: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Ошибка при получении статуса платежа: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.post("/webhook", status_code=200)
async def webhook_received(request: Request, stripe_signature: Optional[str] = Header(None)):
    """
    Обрабатывает уведомления от Stripe Webhook.
    
    Args:
        request: Запрос с данными вебхука
        stripe_signature: Подпись Stripe для верификации
        
    Returns:
        JSONResponse: Ответ об успешной обработке
    """
    try:
        if not STRIPE_SECRET_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Stripe API не настроен"
            )
        
        # Получаем данные запроса
        payload = await request.body()
        sig_header = stripe_signature
        
        if not sig_header and not STRIPE_WEBHOOK_SECRET:
            # Если нет подписи и секрета, просто парсим JSON
            event_data = json.loads(payload)
            event = stripe.Event.construct_from(event_data, stripe.api_key)
        else:
            # Если есть подпись и секрет, проверяем подпись
            if not STRIPE_WEBHOOK_SECRET:
                logger.warning("STRIPE_WEBHOOK_SECRET не найден, пропускаем верификацию подписи")
                event_data = json.loads(payload)
                event = stripe.Event.construct_from(event_data, stripe.api_key)
            else:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, STRIPE_WEBHOOK_SECRET
                )
        
        # Обрабатываем событие
        if event.type == "checkout.session.completed":
            # Платеж успешно выполнен
            session = event.data.object
            metadata = session.get("metadata", {})
            
            logger.info(f"Платеж успешно выполнен: {session.id}")
            logger.info(f"Метаданные: {metadata}")
            
            # Здесь можно добавить код для обработки успешного платежа,
            # например, отправку уведомления пользователю или активацию услуги
            
            # TODO: Реализовать обработку успешного платежа
            # например:
            # user_id = metadata.get("user_id")
            # product_id = metadata.get("product_id")
            # if user_id and product_id:
            #     activate_product_for_user(user_id, product_id)
        
        elif event.type == "payment_intent.succeeded":
            # Платежное намерение успешно выполнено
            payment_intent = event.data.object
            metadata = payment_intent.get("metadata", {})
            
            logger.info(f"Платежное намерение успешно выполнено: {payment_intent.id}")
            logger.info(f"Метаданные: {metadata}")
            
            # TODO: Реализовать обработку успешного платежного намерения
        
        elif event.type == "payment_intent.payment_failed":
            # Платеж не удался
            payment_intent = event.data.object
            metadata = payment_intent.get("metadata", {})
            error_message = payment_intent.get("last_payment_error", {}).get("message", "")
            
            logger.warning(f"Платеж не удался: {payment_intent.id}")
            logger.warning(f"Ошибка: {error_message}")
            logger.warning(f"Метаданные: {metadata}")
            
            # TODO: Реализовать обработку неудачного платежа
        
        else:
            # Другие события
            logger.info(f"Неизвестное событие Stripe: {event.type}")
        
        return JSONResponse(content={"status": "success"})
    
    except stripe.error.SignatureVerificationError as e:
        logger.error(f"Ошибка верификации подписи Stripe: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверная подпись Stripe"
        )
    except stripe.error.StripeError as e:
        logger.error(f"Ошибка Stripe при обработке вебхука: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка Stripe: {str(e)}"
        )
    except json.JSONDecodeError as e:
        logger.error(f"Ошибка декодирования JSON: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный формат JSON"
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке вебхука: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

@router.get("/products", response_model=Dict[str, Any])
async def get_products():
    """
    Возвращает список доступных продуктов для оплаты.
    
    Returns:
        Dict[str, Any]: Список продуктов
    """
    return PRODUCTS