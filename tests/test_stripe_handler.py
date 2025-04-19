"""
Тесты для модуля обработки платежей через Stripe (stripe_handler.py).
"""
import unittest
from unittest.mock import patch, MagicMock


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


if __name__ == '__main__':
    unittest.main()
