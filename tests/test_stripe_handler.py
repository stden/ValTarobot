"""
Тесты для модуля обработки платежей через Stripe (stripe_handler.py).
"""
import unittest
from unittest.mock import patch, MagicMock

from dynamo_models import PaymentModel


class TestStripeHandler(unittest.TestCase):
    """Тесты для модуля обработки платежей через Stripe."""

    def setUp(self):
        """Подготовка тестов."""
        # Патчим модуль stripe_handler
        self.stripe_patcher = patch('stripe_handler.stripe')
        self.mock_stripe = self.stripe_patcher.start()
        
        # Патчим модуль dynamo_models
        self.dynamo_patcher = patch('stripe_handler.PaymentModel')
        self.mock_payment_model = self.dynamo_patcher.start()

    def tearDown(self):
        """Очистка после тестов."""
        self.stripe_patcher.stop()
        self.dynamo_patcher.stop()

    @patch('stripe_handler.create_payment_session')
    def test_create_payment_link(self, mock_create_session):
        """Тест создания ссылки на оплату."""
        from stripe_handler import create_payment_link
        
        # Настраиваем мок для create_payment_session
        mock_session = MagicMock()
        mock_session.url = "https://checkout.stripe.com/pay/test"
        mock_create_session.return_value = mock_session
        
        # Вызываем функцию создания ссылки
        result = create_payment_link(
            telegram_id=12345,
            amount=100,
            currency="RUB",
            description="Тестовый платеж"
        )
        
        # Проверяем результат
        self.assertEqual(result, "https://checkout.stripe.com/pay/test")
        mock_create_session.assert_called_once_with(
            telegram_id=12345,
            amount=100,
            currency="RUB",
            description="Тестовый платеж"
        )

    def test_create_payment_session(self):
        """Тест создания сессии оплаты в Stripe."""
        from stripe_handler import create_payment_session
        
        # Настраиваем мок для stripe.checkout.Session.create
        mock_session = MagicMock()
        mock_session.id = "cs_test_123456"
        mock_session.url = "https://checkout.stripe.com/pay/test"
        mock_session.payment_intent = "pi_test_123456"
        self.mock_stripe.checkout.Session.create.return_value = mock_session
        
        # Настраиваем мок для PaymentModel.create
        mock_payment = MagicMock()
        self.mock_payment_model.create.return_value = mock_payment
        
        # Вызываем функцию создания сессии
        result = create_payment_session(
            telegram_id=12345,
            amount=100,
            currency="RUB",
            description="Тестовый платеж"
        )
        
        # Проверяем результат
        self.assertEqual(result.id, "cs_test_123456")
        self.assertEqual(result.url, "https://checkout.stripe.com/pay/test")
        
        # Проверяем вызов Stripe API
        self.mock_stripe.checkout.Session.create.assert_called_once()
        call_args = self.mock_stripe.checkout.Session.create.call_args[1]
        self.assertEqual(call_args['payment_method_types'], ['card'])
        self.assertEqual(call_args['mode'], 'payment')
        
        # Проверяем создание записи в базе данных
        self.mock_payment_model.create.assert_called_once()
        create_args = self.mock_payment_model.create.call_args[1]
        self.assertEqual(create_args['telegram_id'], 12345)
        self.assertEqual(create_args['amount'], 100)
        self.assertEqual(create_args['currency'], "RUB")
        self.assertEqual(create_args['status'], "pending")

    def test_handle_successful_payment(self):
        """Тест обработки успешного платежа."""
        from stripe_handler import handle_successful_payment
        
        # Настраиваем мок для PaymentModel.get
        mock_payment = MagicMock()
        self.mock_payment_model.get.return_value = mock_payment
        
        # Создаем объект события
        event_object = {
            'id': 'evt_test_123456',
            'data': {
                'object': {
                    'id': 'pi_test_123456',
                    'amount': 10000,  # В центах
                    'status': 'succeeded',
                    'metadata': {
                        'payment_id': 'payment_12345'
                    }
                }
            }
        }
        
        # Вызываем функцию обработки платежа
        result = handle_successful_payment(event_object)
        
        # Проверяем результат
        self.assertTrue(result)
        
        # Проверяем обновление записи в базе данных
        self.mock_payment_model.get.assert_called_once_with('payment_12345')
        mock_payment.save.assert_called_once()
        self.assertEqual(mock_payment.status, 'succeeded')

    def test_handle_failed_payment(self):
        """Тест обработки неудачного платежа."""
        from stripe_handler import handle_failed_payment
        
        # Настраиваем мок для PaymentModel.get
        mock_payment = MagicMock()
        self.mock_payment_model.get.return_value = mock_payment
        
        # Создаем объект события
        event_object = {
            'id': 'evt_test_123456',
            'data': {
                'object': {
                    'id': 'pi_test_123456',
                    'amount': 10000,  # В центах
                    'status': 'failed',
                    'metadata': {
                        'payment_id': 'payment_12345'
                    },
                    'last_payment_error': {
                        'message': 'Карта отклонена'
                    }
                }
            }
        }
        
        # Вызываем функцию обработки платежа
        result = handle_failed_payment(event_object)
        
        # Проверяем результат
        self.assertTrue(result)
        
        # Проверяем обновление записи в базе данных
        self.mock_payment_model.get.assert_called_once_with('payment_12345')
        mock_payment.save.assert_called_once()
        self.assertEqual(mock_payment.status, 'failed')

    def test_get_payment_status(self):
        """Тест получения статуса платежа."""
        from stripe_handler import get_payment_status
        
        # Настраиваем мок для PaymentModel.get
        mock_payment = MagicMock()
        mock_payment.status = 'succeeded'
        mock_payment.amount = 100
        mock_payment.currency = 'RUB'
        self.mock_payment_model.get.return_value = mock_payment
        
        # Вызываем функцию получения статуса
        result = get_payment_status('payment_12345')
        
        # Проверяем результат
        self.assertEqual(result['status'], 'succeeded')
        self.assertEqual(result['amount'], 100)
        self.assertEqual(result['currency'], 'RUB')
        
        # Проверяем получение записи из базы данных
        self.mock_payment_model.get.assert_called_once_with('payment_12345')

    def test_get_user_payments(self):
        """Тест получения списка платежей пользователя."""
        from stripe_handler import get_user_payments
        
        # Настраиваем мок для PaymentModel.scan
        mock_payment1 = MagicMock()
        mock_payment1.payment_id = 'payment_12345'
        mock_payment1.status = 'succeeded'
        mock_payment1.amount = 100
        
        mock_payment2 = MagicMock()
        mock_payment2.payment_id = 'payment_67890'
        mock_payment2.status = 'pending'
        mock_payment2.amount = 200
        
        self.mock_payment_model.scan.return_value = [mock_payment1, mock_payment2]
        
        # Вызываем функцию получения платежей
        result = get_user_payments(12345)
        
        # Проверяем результат
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]['payment_id'], 'payment_12345')
        self.assertEqual(result[0]['status'], 'succeeded')
        self.assertEqual(result[0]['amount'], 100)
        self.assertEqual(result[1]['payment_id'], 'payment_67890')
        
        # Проверяем вызов метода сканирования
        self.mock_payment_model.scan.assert_called_once()
        filter_condition = self.mock_payment_model.scan.call_args[1]['filter_condition']
        self.assertIsNotNone(filter_condition)


if __name__ == '__main__':
    unittest.main()